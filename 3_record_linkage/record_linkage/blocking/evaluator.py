"""Valutatore delle strategie di blocking (Pair Completeness & Reduction Ratio)."""

from __future__ import annotations

import time
from typing import Iterable

from record_linkage.domain.models import BlockingMetrics, EntityRecord

from .base import BlockingStrategy, total_cross_source_pairs


def _canonical_key(id_a: str, id_b: str) -> tuple[str, str]:
    return (id_a, id_b) if id_a < id_b else (id_b, id_a)


class BlockingEvaluator:
    """Calcola PC, RR, numero coppie candidate e latenza di una strategia di blocking."""

    def evaluate(
        self,
        strategy: BlockingStrategy,
        records_by_source: dict[str, list[EntityRecord]],
        positive_pairs: Iterable[tuple[str, str]],
    ) -> BlockingMetrics:
        pos_keys = {_canonical_key(a, b) for a, b in positive_pairs}
        total_possible = total_cross_source_pairs(records_by_source)

        t0 = time.perf_counter()
        candidates = strategy.generate_pairs(records_by_source)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0

        cand_keys = {p.canonical_key for p in candidates}
        tp_found = len(pos_keys & cand_keys)
        total_pos = len(pos_keys)

        pc = (tp_found / total_pos) if total_pos > 0 else 1.0
        rr = (1.0 - (len(cand_keys) / total_possible)) if total_possible > 0 else 1.0

        return BlockingMetrics(
            strategy=strategy.name,
            candidate_pairs=len(cand_keys),
            total_possible_pairs=total_possible,
            true_positives_found=tp_found,
            total_true_positives=total_pos,
            pair_completeness=pc,
            reduction_ratio=rr,
            elapsed_ms=elapsed_ms,
        )
