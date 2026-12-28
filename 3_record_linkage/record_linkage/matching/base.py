"""Interfaccia astratta per le strategie di entity matching (GoF Strategy)."""

from __future__ import annotations

from abc import ABC, abstractmethod

from record_linkage.domain.models import CandidateList, CandidatePair, MatchDecision


class MatchingStrategy(ABC):
    """Contratto comune per matcher a regole, System One e ComEM."""

    name: str

    @abstractmethod
    def match_pairs(self, pairs: list[CandidatePair]) -> list[MatchDecision]:
        """Valuta una lista di coppie candidate e restituisce le decisioni."""

    def match_candidate_lists(
        self, candidate_lists: list[CandidateList]
    ) -> list[MatchDecision]:
        """Adattatore predefinito per matcher pairwise eseguiti su CandidateList."""
        pair_map: dict[tuple[str, str], CandidatePair] = {}
        for clist in candidate_lists:
            for cand, score in zip(
                clist.candidates,
                clist.scores if clist.scores else (0.0,) * len(clist.candidates),
                strict=True,
            ):
                if clist.anchor.record_id < cand.record_id:
                    pair = CandidatePair(clist.anchor, cand, clist.blocking, score)
                else:
                    pair = CandidatePair(cand, clist.anchor, clist.blocking, score)
                pair_map.setdefault(pair.canonical_key, pair)
        return self.match_pairs([pair_map[k] for k in sorted(pair_map.keys())])
