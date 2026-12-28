"""Strategie di matching (baseline non-LLM e framework ComEM)."""

from .base import MatchingStrategy
from .rule_based import RuleBasedMatcher

__all__ = ["MatchingStrategy", "RuleBasedMatcher"]
