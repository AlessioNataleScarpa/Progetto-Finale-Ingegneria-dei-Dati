"""Pipeline composta ComEM (2 stadi) unificata su System One e Gemma 4 31B."""

from __future__ import annotations

from typing import Literal

from record_linkage.domain.errors import ConfigurationError
from record_linkage.domain.models import CandidateList, CandidatePair, MatchDecision
from record_linkage.matching.base import MatchingStrategy
from record_linkage.models.factory import ModelFactory
from record_linkage.models.resilient_proxy import ResilientChatClient, ResilientDecisionClient

from .strategies import (
    GenerativeComEMStrategy,
    SystemOneComparingStrategy,
    SystemOneMatchingStrategy,
    SystemOneSelectingStrategy,
)

COMEM_PRESETS: tuple[str, ...] = (
    "clef_matching_only",
    "clef_comem",
    "gemini_selecting_only",
    "comem_system_one",
    "comem_system_one_multi",
    "comem_gemma_4_31b",
    "comem_gemma_4_31b_multi",
)


class ComEMMatcher(MatchingStrategy):
    """Framework Compound Entity Matching potenziato (System One + 1-to-N + Gemma 4 31B).

    Stadio 1 (opzionale): ranking/filtering locale top-k via Matching (`Noul`) o Comparing (`Choice`).
    Stadio 2: selezione globale sui top-k via System One (`Choice` 1-a-1 o multi-`Noul` 1-a-N)
              oppure LLM generativo (`gemma-4-31b-it` via Google AI Studio + LangChain).
    """

    def __init__(
        self,
        *,
        name: str = "comem_system_one",
        stage1_client: ResilientDecisionClient | None = None,
        stage2_decision_client: ResilientDecisionClient | None = None,
        stage2_chat_client: ResilientChatClient | None = None,
        ranking_strategy: Literal["matching", "comparing", "none"] = "matching",
        comparing_mode: Literal["all", "bubble", "knockout"] = "bubble",
        cardinality_mode: Literal["one_to_one", "one_to_many"] = "one_to_one",
        top_k: int = 4,
        match_threshold: float = 0.5,
    ) -> None:
        if stage2_decision_client is not None and stage2_chat_client is not None:
            raise ConfigurationError(
                "Specificare solo uno tra stage2_decision_client e stage2_chat_client."
            )
        if ranking_strategy != "none" and stage1_client is None:
            raise ConfigurationError(
                f"ranking_strategy='{ranking_strategy}' richiede stage1_client."
            )
        if ranking_strategy == "none" and stage2_decision_client is None and stage2_chat_client is None:
            raise ConfigurationError("Configurare almeno uno stadio per ComEMMatcher.")

        self.name = name
        self.ranking_strategy = ranking_strategy
        self.comparing_mode = comparing_mode
        self.cardinality_mode = cardinality_mode
        self.top_k = max(1, top_k)
        self.match_threshold = match_threshold

        self._matcher_stage1 = (
            SystemOneMatchingStrategy(stage1_client, threshold=match_threshold)
            if stage1_client is not None
            else None
        )
        self._comparer_stage1 = (
            SystemOneComparingStrategy(stage1_client)
            if stage1_client is not None and ranking_strategy == "comparing"
            else None
        )
        self._selector_sys1 = (
            SystemOneSelectingStrategy(
                stage2_decision_client,
                cardinality_mode=cardinality_mode,
                multi_threshold=match_threshold,
            )
            if stage2_decision_client is not None
            else None
        )
        self._selector_gen = (
            GenerativeComEMStrategy(
                stage2_chat_client,
                cardinality_mode=cardinality_mode,
            )
            if stage2_chat_client is not None
            else None
        )

    @classmethod
    def from_preset(
        cls,
        preset: str,
        factory: ModelFactory,
        *,
        top_k: int = 4,
        match_threshold: float = 0.5,
        auto_bootstrap_clef: bool = True,
    ) -> ComEMMatcher:
        key = preset.strip().lower()
        if key == "clef_matching_only":
            clef = factory.create_decision_client("clef-flash", auto_bootstrap=auto_bootstrap_clef)
            return cls(
                name=key,
                stage1_client=clef,
                ranking_strategy="matching",
                top_k=top_k,
                match_threshold=match_threshold,
            )
        if key == "clef_comem":
            clef = factory.create_decision_client("clef-flash", auto_bootstrap=auto_bootstrap_clef)
            return cls(
                name=key,
                stage1_client=clef,
                stage2_decision_client=clef,
                ranking_strategy="matching",
                cardinality_mode="one_to_one",
                top_k=top_k,
                match_threshold=match_threshold,
            )
        if key == "gemini_selecting_only":
            gem = factory.create_decision_client("gemini-decision-2")
            return cls(
                name=key,
                stage2_decision_client=gem,
                ranking_strategy="none",
                cardinality_mode="one_to_one",
                top_k=top_k,
                match_threshold=match_threshold,
            )
        if key == "comem_system_one":
            clef = factory.create_decision_client("clef-flash", auto_bootstrap=auto_bootstrap_clef)
            gem = factory.create_decision_client("gemini-decision-2")
            return cls(
                name=key,
                stage1_client=clef,
                stage2_decision_client=gem,
                ranking_strategy="matching",
                cardinality_mode="one_to_one",
                top_k=top_k,
                match_threshold=match_threshold,
            )
        if key == "comem_system_one_multi":
            clef = factory.create_decision_client("clef-flash", auto_bootstrap=auto_bootstrap_clef)
            gem = factory.create_decision_client("gemini-decision-2")
            return cls(
                name=key,
                stage1_client=clef,
                stage2_decision_client=gem,
                ranking_strategy="matching",
                cardinality_mode="one_to_many",
                top_k=top_k,
                match_threshold=match_threshold,
            )
        if key == "comem_gemma_4_31b":
            clef = factory.create_decision_client("clef-flash", auto_bootstrap=auto_bootstrap_clef)
            gemma = factory.create_chat_client("gemma-4-31b-it")
            return cls(
                name=key,
                stage1_client=clef,
                stage2_chat_client=gemma,
                ranking_strategy="matching",
                cardinality_mode="one_to_one",
                top_k=top_k,
                match_threshold=match_threshold,
            )
        if key == "comem_gemma_4_31b_multi":
            clef = factory.create_decision_client("clef-flash", auto_bootstrap=auto_bootstrap_clef)
            gemma = factory.create_chat_client("gemma-4-31b-it")
            return cls(
                name=key,
                stage1_client=clef,
                stage2_chat_client=gemma,
                ranking_strategy="matching",
                cardinality_mode="one_to_many",
                top_k=top_k,
                match_threshold=match_threshold,
            )
        raise ConfigurationError(
            f"Preset ComEM sconosciuto: '{preset}'. Valori validi: {', '.join(COMEM_PRESETS)}."
        )

    def _run_for_list(self, clist: CandidateList) -> list[MatchDecision]:
        cands = list(clist.candidates)
        if not cands:
            return []

        n = len(cands)
        if self.ranking_strategy == "matching" and self._matcher_stage1 is not None:
            ranked_indexes, stage1_scores = self._matcher_stage1.pointwise_rank(clist)
        elif self.ranking_strategy == "comparing" and self._comparer_stage1 is not None:
            ranked_indexes, stage1_scores = self._comparer_stage1.pairwise_rank(
                clist, mode=self.comparing_mode, top_k=self.top_k
            )
        else:
            ranked_indexes = list(range(n))
            stage1_scores = list(clist.scores) if clist.scores else [0.0] * n

        # Stage-1-only mode (es. clef_matching_only)
        if self._selector_sys1 is None and self._selector_gen is None:
            return [
                MatchDecision(
                    record_id_a=clist.anchor.record_id,
                    record_id_b=cands[i].record_id,
                    blocking=clist.blocking,
                    metodo=self.name,
                    punteggio=min(1.0, max(0.0, stage1_scores[i])),
                    match=1 if stage1_scores[i] >= self.match_threshold else 0,
                    details={"stage1_score": round(stage1_scores[i], 4), "stage2": False},
                )
                for i in range(n)
            ]

        # Stage 2 only on top-k candidates (mitiga position bias e riduce costi)
        selected_indexes = ranked_indexes[: self.top_k]
        selected_cands = [cands[i] for i in selected_indexes]

        if self._selector_sys1 is not None:
            stage2_out = self._selector_sys1.select(clist.anchor, selected_cands)
        else:
            assert self._selector_gen is not None
            stage2_out = self._selector_gen.select(clist.anchor, selected_cands)

        final_match: dict[int, int] = {}
        final_score: dict[int, float] = {}
        for local_pos, orig_idx in enumerate(selected_indexes):
            m, prob = stage2_out[local_pos]
            final_match[orig_idx] = m
            final_score[orig_idx] = prob

        decisions: list[MatchDecision] = []
        for idx, cand in enumerate(cands):
            in_topk = idx in final_match
            s1 = stage1_scores[idx] if idx < len(stage1_scores) else 0.0
            score = final_score[idx] if in_topk else min(s1, max(0.0, self.match_threshold - 0.1))
            match_val = final_match[idx] if in_topk else 0
            decisions.append(
                MatchDecision(
                    record_id_a=clist.anchor.record_id,
                    record_id_b=cand.record_id,
                    blocking=clist.blocking,
                    metodo=self.name,
                    punteggio=min(1.0, max(0.0, score)),
                    match=match_val,
                    details={
                        "stage1_score": round(s1, 4),
                        "in_topk": in_topk,
                        "cardinality_mode": self.cardinality_mode,
                    },
                )
            )
        return decisions

    def match_candidate_lists(self, candidate_lists: list[CandidateList]) -> list[MatchDecision]:
        """Esegue ComEM sulle CandidateList preservando la vista anchor -> candidati."""
        all_decisions: list[MatchDecision] = []
        for clist in candidate_lists:
            all_decisions.extend(self._run_for_list(clist))
        return all_decisions

    def match_pairs(self, pairs: list[CandidatePair]) -> list[MatchDecision]:
        """Raggruppa coppie per anchor, esegue ComEM e restituisce decisioni canoniche."""
        if not pairs:
            return []
        by_anchor: dict[str, list[CandidatePair]] = {}
        for pair in pairs:
            by_anchor.setdefault(pair.record_id_a, []).append(pair)

        candidate_lists: list[CandidateList] = []
        for anchor_id in sorted(by_anchor.keys()):
            group = by_anchor[anchor_id]
            anchor = group[0].record_a
            blocking = group[0].blocking
            candidate_lists.append(
                CandidateList(
                    anchor=anchor,
                    candidates=tuple(p.record_b for p in group),
                    blocking=blocking,
                    scores=tuple(p.blocking_score for p in group),
                )
            )
        return self.match_candidate_lists(candidate_lists)
