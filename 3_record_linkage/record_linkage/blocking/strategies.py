"""Implementazioni concrete delle strategie di blocking per il dominio Film."""

from __future__ import annotations

import math
from collections import defaultdict

from record_linkage.domain.models import CandidateList, CandidatePair, EntityRecord

from .base import BlockingStrategy

_STOPWORDS: frozenset[str] = frozenset(
    {
        "the",
        "and",
        "for",
        "of",
        "in",
        "on",
        "to",
        "at",
        "by",
        "il",
        "lo",
        "la",
        "li",
        "gli",
        "le",
        "un",
        "uno",
        "una",
        "di",
        "del",
        "dello",
        "della",
        "dei",
        "degli",
        "delle",
        "da",
        "con",
        "per",
        "non",
        "che",
    }
)


def _canonical_pair(
    a: EntityRecord, b: EntityRecord, blocking: str, score: float = 1.0
) -> CandidatePair:
    if a.record_id < b.record_id:
        return CandidatePair(record_a=a, record_b=b, blocking=blocking, blocking_score=score)
    return CandidatePair(record_a=b, record_b=a, blocking=blocking, blocking_score=score)


class YearDirectorBlocker(BlockingStrategy):
    """B1: Standard Blocking multi-chiave con tolleranza anno ±1.

    Genera chiavi di blocco su:
    - `(anno_bucket, prefisso_titolo_4char)` per ogni titolo non vuoto (IT/orig/EN)
    - `(anno_bucket, cognome_regista)` per ogni regista non vuoto
    - fallback `title_exact:<titolo_norm>` se l'anno e' mancante
    """

    name = "anno_regia"

    def __init__(self, *, year_tolerance: int = 1, title_prefix_len: int = 4) -> None:
        self.year_tolerance = max(0, year_tolerance)
        self.title_prefix_len = max(2, title_prefix_len)

    def _keys_for(self, record: EntityRecord) -> set[str]:
        keys: set[str] = set()
        year = record.year_int()
        titles = record.all_titles(normalized=True)
        directors = record.director_names(normalized=True)

        if year is None:
            for title in titles:
                keys.add(f"noyear_t:{title}")
            for director in directors:
                surname = director.split()[-1] if director.split() else ""
                if len(surname) >= 3:
                    keys.add(f"noyear_d:{surname}")
            return keys

        year_buckets = range(year - self.year_tolerance, year + self.year_tolerance + 1)
        for y in year_buckets:
            for title in titles:
                compact = title.replace(" ", "")
                if compact:
                    keys.add(f"yt:{y}:{compact[: self.title_prefix_len]}")
            for director in directors:
                tokens = director.split()
                if tokens:
                    surname = tokens[-1]
                    if len(surname) >= 2:
                        keys.add(f"yd:{y}:{surname}")
        return keys

    def generate_pairs(
        self, records_by_source: dict[str, list[EntityRecord]]
    ) -> list[CandidatePair]:
        buckets: dict[str, list[EntityRecord]] = defaultdict(list)
        for source in sorted(records_by_source.keys()):
            for rec in records_by_source[source]:
                for key in self._keys_for(rec):
                    buckets[key].append(rec)

        pair_map: dict[tuple[str, str], CandidatePair] = {}
        pair_hits: dict[tuple[str, str], int] = defaultdict(int)

        for key in sorted(buckets.keys()):
            group = buckets[key]
            if len(group) < 2:
                continue
            for i, rec_a in enumerate(group):
                for rec_b in group[i + 1 :]:
                    if rec_a.source == rec_b.source:
                        continue
                    pair_key = (
                        (rec_a.record_id, rec_b.record_id)
                        if rec_a.record_id < rec_b.record_id
                        else (rec_b.record_id, rec_a.record_id)
                    )
                    pair_hits[pair_key] += 1
                    if pair_key not in pair_map:
                        pair_map[pair_key] = _canonical_pair(rec_a, rec_b, self.name, 0.0)

        result: list[CandidatePair] = []
        max_hits = max(pair_hits.values(), default=1)
        for pair_key in sorted(pair_map.keys()):
            base = pair_map[pair_key]
            norm_score = min(1.0, pair_hits[pair_key] / max_hits)
            result.append(
                CandidatePair(
                    record_a=base.record_a,
                    record_b=base.record_b,
                    blocking=self.name,
                    blocking_score=round(norm_score, 4),
                )
            )
        return result


class TokenTrigramTopKBlocker(BlockingStrategy):
    """B2: Indice invertito Token + Trigrammi con retrieval IDF Top-N per anchor (stile Sparkly).

    Eccellente per titoli tradotti (IT vs EN), refusi e come stadio di retrieval per ComEM.
    """

    name = "token_trigram_topk"

    def __init__(
        self,
        *,
        top_n: int = 10,
        min_score: float = 0.05,
        max_posting_fraction: float = 0.25,
    ) -> None:
        self.top_n = max(1, top_n)
        self.min_score = max(0.0, min_score)
        self.max_posting_fraction = max(0.01, min(1.0, max_posting_fraction))

    @staticmethod
    def _features(record: EntityRecord) -> set[str]:
        text = record.blocking_text()
        if not text:
            return set()
        feats: set[str] = set()
        tokens = [t for t in text.split() if len(t) >= 2 and t not in _STOPWORDS]
        for tok in tokens:
            feats.add(f"w:{tok}")
            if len(tok) >= 3:
                for i in range(len(tok) - 2):
                    feats.add(f"g:{tok[i : i + 3]}")
        return feats

    def _build_index(
        self, all_records: list[EntityRecord]
    ) -> tuple[dict[str, set[str]], dict[str, list[EntityRecord]], dict[str, float]]:
        feat_by_id: dict[str, set[str]] = {}
        inverted: dict[str, list[EntityRecord]] = defaultdict(list)
        for rec in all_records:
            feats = self._features(rec)
            feat_by_id[rec.record_id] = feats
            for feat in feats:
                inverted[feat].append(rec)

        n_docs = max(1, len(all_records))
        max_df = max(2, int(n_docs * self.max_posting_fraction))
        idf: dict[str, float] = {}
        filtered_inv: dict[str, list[EntityRecord]] = {}
        for feat, docs in inverted.items():
            df = len(docs)
            if df > max_df and n_docs >= 10:
                continue
            filtered_inv[feat] = docs
            idf[feat] = math.log((n_docs + 1.0) / (df + 1.0)) + 1.0
        return feat_by_id, filtered_inv, idf

    def _top_k_for_anchor(
        self,
        anchor: EntityRecord,
        feat_by_id: dict[str, set[str]],
        inverted: dict[str, list[EntityRecord]],
        idf: dict[str, float],
        *,
        top_n: int,
    ) -> list[tuple[float, EntityRecord]]:
        a_feats = feat_by_id.get(anchor.record_id, set())
        if not a_feats:
            return []
        a_norm = math.sqrt(sum(idf[f] ** 2 for f in a_feats if f in idf)) or 1.0

        dot: dict[str, float] = defaultdict(float)
        cand_map: dict[str, EntityRecord] = {}
        for feat in a_feats:
            weight = idf.get(feat)
            if weight is None:
                continue
            w2 = weight * weight
            for cand in inverted[feat]:
                if cand.source == anchor.source:
                    continue
                dot[cand.record_id] += w2
                cand_map[cand.record_id] = cand

        scored: list[tuple[float, EntityRecord]] = []
        for cid, num in dot.items():
            c_feats = feat_by_id[cid]
            c_norm = math.sqrt(sum(idf[f] ** 2 for f in c_feats if f in idf)) or 1.0
            score = num / (a_norm * c_norm)
            if score >= self.min_score:
                scored.append((round(min(1.0, score), 4), cand_map[cid]))

        scored.sort(key=lambda item: (-item[0], item[1].record_id))
        return scored[:top_n]

    def generate_candidate_lists(
        self,
        records_by_source: dict[str, list[EntityRecord]],
        *,
        top_n: int | None = None,
    ) -> list[CandidateList]:
        k = self.top_n if top_n is None else max(1, top_n)
        all_records = [
            rec
            for source in sorted(records_by_source.keys())
            for rec in records_by_source[source]
        ]
        feat_by_id, inverted, idf = self._build_index(all_records)
        lists: list[CandidateList] = []
        for anchor in all_records:
            top = self._top_k_for_anchor(anchor, feat_by_id, inverted, idf, top_n=k)
            if not top:
                continue
            lists.append(
                CandidateList(
                    anchor=anchor,
                    candidates=tuple(rec for _, rec in top),
                    blocking=self.name,
                    scores=tuple(score for score, _ in top),
                )
            )
        return lists

    def generate_pairs(
        self, records_by_source: dict[str, list[EntityRecord]]
    ) -> list[CandidatePair]:
        lists = self.generate_candidate_lists(records_by_source, top_n=self.top_n)
        pair_scores: dict[tuple[str, str], float] = {}
        pair_objs: dict[tuple[str, str], CandidatePair] = {}
        for clist in lists:
            for cand, score in zip(clist.candidates, clist.scores, strict=True):
                pair = _canonical_pair(clist.anchor, cand, self.name, score)
                key = pair.canonical_key
                if key not in pair_scores or score > pair_scores[key]:
                    pair_scores[key] = score
                    pair_objs[key] = pair
        return [pair_objs[k] for k in sorted(pair_objs.keys())]
