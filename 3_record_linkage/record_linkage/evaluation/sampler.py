"""Generatore deterministico del campione per annotazione manuale (ann_coppie.csv)."""

from __future__ import annotations

import random
import re
from pathlib import Path

from rapidfuzz import fuzz

from record_linkage.domain.models import CandidatePair, EntityRecord, MatchDecision
from record_linkage.io.writers import _atomic_write_csv
from record_linkage.matching.rule_based import RuleBasedMatcher

_NUMBER_TOKEN_RE = re.compile(r"\b(\d+|ii|iii|iv|vi|vii|viii|ix)\b")


def _detect_hard_reason(
    a: EntityRecord,
    b: EntityRecord,
    rule_decision: MatchDecision,
    alt_match_map: dict[tuple[str, str], int] | None = None,
) -> str | None:
    """Riconosce coppie difficili: remake, sequel, stesso regista o disaccordo tra matcher."""
    key = rule_decision.canonical_key
    if alt_match_map is not None and key in alt_match_map:
        if alt_match_map[key] != rule_decision.match:
            return "disaccordo_metodi"

    titles_a = a.all_titles(normalized=True)
    titles_b = b.all_titles(normalized=True)
    max_title_sim = 0.0
    for ta in titles_a:
        for tb in titles_b:
            sim = fuzz.token_sort_ratio(ta, tb) / 100.0
            if sim > max_title_sim:
                max_title_sim = sim

    ya, yb = a.year_int(), b.year_int()
    year_diff = abs(ya - yb) if (ya is not None and yb is not None) else None

    # 1. Remake / omonimo di anni diversi
    if max_title_sim >= 0.80 and year_diff is not None and year_diff >= 2:
        return "remake_o_anno_diverso"

    # 2. Sequel / parte numerata diversa
    nums_a = {m for t in titles_a for m in _NUMBER_TOKEN_RE.findall(t)}
    nums_b = {m for t in titles_b for m in _NUMBER_TOKEN_RE.findall(t)}
    if max_title_sim >= 0.70 and nums_a != nums_b:
        return "sequel_o_capitolo_diverso"

    # 3. Stesso regista + anni vicini ma titolo diverso
    dir_sim = rule_decision.details.get("sim_director")
    if (
        isinstance(dir_sim, (int, float))
        and dir_sim >= 0.5
        and year_diff is not None
        and year_diff <= 2
        and max_title_sim < 0.75
    ):
        return "stesso_regista_titolo_diverso"

    # 4. Zona grigia del punteggio a regole
    if 0.55 <= rule_decision.punteggio < 0.80:
        return "zona_grigia_score"

    return None


class AnnotationSampler:
    """Estrae >= 200 coppie stratificate lasciando `match` e `annotatore` vuoti per l'utente."""

    def __init__(
        self,
        *,
        total_samples: int = 220,
        hard_target: int = 80,
        positive_target: int = 80,
        seed: int = 42,
        rule_matcher: RuleBasedMatcher | None = None,
    ) -> None:
        self.total_samples = max(1, total_samples)
        self.hard_target = hard_target
        self.positive_target = positive_target
        self.seed = seed
        self.rule_matcher = rule_matcher or RuleBasedMatcher()

    def build_sample(
        self,
        pairs: list[CandidatePair],
        *,
        secondary_decisions: list[MatchDecision] | None = None,
    ) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
        """Restituisce `(righe_ann_coppie, righe_contesto)` con etichette vuote."""
        rng = random.Random(self.seed)

        # Deduplica coppie canoniche
        unique_map: dict[tuple[str, str], CandidatePair] = {}
        for p in pairs:
            unique_map.setdefault(p.canonical_key, p)
        unique_pairs = [unique_map[k] for k in sorted(unique_map.keys())]

        rule_decs = self.rule_matcher.match_pairs(unique_pairs)
        alt_map: dict[tuple[str, str], int] | None = None
        if secondary_decisions is not None:
            alt_map = {d.canonical_key: d.match for d in secondary_decisions}

        hard_pool: list[tuple[CandidatePair, MatchDecision, str]] = []
        pos_pool: list[tuple[CandidatePair, MatchDecision, str]] = []
        neg_pool: list[tuple[CandidatePair, MatchDecision, str]] = []

        for pair, dec in zip(unique_pairs, rule_decs, strict=True):
            hard_reason = _detect_hard_reason(pair.record_a, pair.record_b, dec, alt_map)
            if hard_reason is not None:
                hard_pool.append((pair, dec, hard_reason))
            elif dec.match == 1:
                pos_pool.append((pair, dec, "probabile_match"))
            else:
                neg_pool.append((pair, dec, "probabile_non_match"))

        rng.shuffle(hard_pool)
        rng.shuffle(pos_pool)
        rng.shuffle(neg_pool)

        chosen: list[tuple[CandidatePair, MatchDecision, str, int]] = []
        selected_keys: set[tuple[str, str]] = set()

        def _take(
            pool: list[tuple[CandidatePair, MatchDecision, str]],
            limit: int,
            is_hard: int,
        ) -> None:
            count = 0
            for item in pool:
                if count >= limit or len(chosen) >= self.total_samples:
                    break
                key = item[0].canonical_key
                if key in selected_keys:
                    continue
                selected_keys.add(key)
                chosen.append((item[0], item[1], item[2], is_hard))
                count += 1

        _take(hard_pool, self.hard_target, 1)
        _take(pos_pool, self.positive_target, 0)
        neg_target = max(0, self.total_samples - len(chosen))
        _take(neg_pool, neg_target, 0)

        # Riempi eventuali slot residui se uno strato aveva meno elementi del target
        if len(chosen) < self.total_samples:
            for pool, is_hard in ((hard_pool, 1), (pos_pool, 0), (neg_pool, 0)):
                _take(pool, self.total_samples - len(chosen), is_hard)

        rng.shuffle(chosen)

        ann_rows: list[dict[str, str]] = []
        ctx_rows: list[dict[str, str]] = []
        for pair, dec, reason, is_hard in chosen:
            a, b = pair.record_a, pair.record_b
            # match e annotatore restano STRETTAMENTE VUOTI per la verifica manuale
            ann_rows.append(
                {
                    "record_id_a": a.record_id,
                    "record_id_b": b.record_id,
                    "match": "",
                    "difficile": str(is_hard),
                    "annotatore": "",
                }
            )
            ctx_rows.append(
                {
                    "record_id_a": a.record_id,
                    "record_id_b": b.record_id,
                    "difficile": str(is_hard),
                    "motivo_campione": reason,
                    "score_regole": f"{dec.punteggio:.4f}",
                    "titolo_a": a.primary_title(),
                    "titolo_b": b.primary_title(),
                    "anno_a": a.get("anno"),
                    "anno_b": b.get("anno"),
                    "regia_a": a.get("regia"),
                    "regia_b": b.get("regia"),
                    "durata_a": a.get("durata_min"),
                    "durata_b": b.get("durata_min"),
                }
            )
        return ann_rows, ctx_rows

    def write_sample(
        self,
        pairs: list[CandidatePair],
        output_csv: str | Path,
        *,
        context_csv: str | Path | None = None,
        secondary_decisions: list[MatchDecision] | None = None,
    ) -> dict[str, int]:
        ann_rows, ctx_rows = self.build_sample(
            pairs, secondary_decisions=secondary_decisions
        )
        out_path = Path(output_csv)
        _atomic_write_csv(
            out_path,
            ["record_id_a", "record_id_b", "match", "difficile", "annotatore"],
            ann_rows,
        )
        ctx_path = (
            Path(context_csv)
            if context_csv is not None
            else out_path.with_name(f"{out_path.stem}_contesto.csv")
        )
        _atomic_write_csv(
            ctx_path,
            [
                "record_id_a",
                "record_id_b",
                "difficile",
                "motivo_campione",
                "score_regole",
                "titolo_a",
                "titolo_b",
                "anno_a",
                "anno_b",
                "regia_a",
                "regia_b",
                "durata_a",
                "durata_b",
            ],
            ctx_rows,
        )
        return {
            "total": len(ann_rows),
            "hard": sum(1 for r in ann_rows if r["difficile"] == "1"),
        }
