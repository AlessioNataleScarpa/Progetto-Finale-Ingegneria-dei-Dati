"""Strategie di blocking e valutatore (PC / RR) per la Fase 3."""

from .base import BlockingStrategy, total_cross_source_pairs
from .evaluator import BlockingEvaluator
from .strategies import TokenTrigramTopKBlocker, YearDirectorBlocker

__all__ = [
    "BlockingEvaluator",
    "BlockingStrategy",
    "TokenTrigramTopKBlocker",
    "YearDirectorBlocker",
    "total_cross_source_pairs",
]
