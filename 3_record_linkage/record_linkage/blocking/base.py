"""Interfaccia astratta per le strategie di blocking (GoF Strategy)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from record_linkage.domain.models import CandidateList, CandidatePair, EntityRecord


def total_cross_source_pairs(records_by_source: dict[str, list[EntityRecord]]) -> int:
    """Calcola la cardinalita' del prodotto cartesiano cross-sorgente."""
    sources = sorted(records_by_source.keys())
    total = 0
    for i, src_a in enumerate(sources):
        len_a = len(records_by_source[src_a])
        for src_b in sources[i + 1 :]:
            total += len_a * len(records_by_source[src_b])
    return total


class BlockingStrategy(ABC):
    """Contratto comune per le strategie di blocking multi-sorgente."""

    name: str

    @abstractmethod
    def generate_pairs(
        self, records_by_source: dict[str, list[EntityRecord]]
    ) -> list[CandidatePair]:
        """Restituisce coppie candidate cross-sorgente deduplicate e ordinate."""

    def generate_candidate_lists(
        self,
        records_by_source: dict[str, list[EntityRecord]],
        *,
        top_n: int = 10,
    ) -> list[CandidateList]:
        """Costruisce viste ComEM (anchor -> top-N candidati) a partire dalle coppie."""
        pairs = self.generate_pairs(records_by_source)
        by_id: dict[str, EntityRecord] = {
            rec.record_id: rec
            for recs in records_by_source.values()
            for rec in recs
        }
        grouped: dict[str, list[tuple[float, EntityRecord]]] = {}
        for pair in pairs:
            grouped.setdefault(pair.record_id_a, []).append(
                (pair.blocking_score, pair.record_b)
            )
            grouped.setdefault(pair.record_id_b, []).append(
                (pair.blocking_score, pair.record_a)
            )

        lists: list[CandidateList] = []
        for anchor_id in sorted(by_id.keys()):
            cands = grouped.get(anchor_id, [])
            if not cands:
                continue
            cands.sort(key=lambda item: (-item[0], item[1].record_id))
            selected = cands[:top_n]
            lists.append(
                CandidateList(
                    anchor=by_id[anchor_id],
                    candidates=tuple(rec for _, rec in selected),
                    blocking=self.name,
                    scores=tuple(score for score, _ in selected),
                )
            )
        return lists
