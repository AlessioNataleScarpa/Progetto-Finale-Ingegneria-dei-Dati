"""Strategie ComEM (Matching, Comparing, Selecting 1-a-1 & 1-a-N) per System One e Gemma 4 31B."""

from __future__ import annotations

from typing import Literal

from record_linkage.domain.models import CandidateList, EntityRecord
from record_linkage.models.resilient_proxy import ResilientChatClient, ResilientDecisionClient

from .schemas import (
    MATCHING_TEMPLATE,
    MULTI_SELECTING_TEMPLATE,
    SELECTING_TEMPLATE,
    build_comparing_question,
    build_matching_question,
    build_multi_selecting_questions,
    build_selecting_question,
    format_compare_state,
    format_pair_state,
    format_selection_state,
    parse_multi_selection_indices,
    parse_selection_index,
    parse_yes_no,
)


class SystemOneMatchingStrategy:
    """Matching locale (Noul) con probabilita' calibrate in [0, 1] e 0 output token."""

    def __init__(self, client: ResilientDecisionClient, *, threshold: float = 0.5) -> None:
        self.client = client
        self.threshold = threshold

    def score_candidates(self, candidate_list: CandidateList) -> list[float]:
        """Restituisce p(match) per ogni candidato dell'anchor."""
        if not candidate_list.candidates:
            return []
        question = {"same": build_matching_question()}
        scores: list[float] = []
        for cand in candidate_list.candidates:
            state = format_pair_state(candidate_list.anchor, cand)
            resp = self.client.decide(state, question, strategy="comem_matching")
            ans = resp.answers["same"]
            scores.append(float(ans.noul))
        return scores

    def pointwise_rank(self, candidate_list: CandidateList) -> tuple[list[int], list[float]]:
        """Ordina gli indici dei candidati per p(match) decrescente."""
        scores = self.score_candidates(candidate_list)
        indexes = sorted(
            range(len(scores)),
            key=lambda i: (-scores[i], candidate_list.candidates[i].record_id),
        )
        return indexes, scores


class SystemOneComparingStrategy:
    """Comparing con swap d'ordine (mitiga position bias) e ranking all/bubble/knockout."""

    def __init__(self, client: ResilientDecisionClient, *, compare_twice: bool = True) -> None:
        self.client = client
        self.compare_twice = compare_twice

    def compare_pair(
        self, anchor: EntityRecord, cand_a: EntityRecord, cand_b: EntityRecord
    ) -> float:
        """Restituisce score > 0 se cand_a e' preferito a cand_b rispetto ad anchor."""
        q = {"better": build_comparing_question()}

        s1 = format_compare_state(anchor, cand_a, cand_b)
        r1 = self.client.decide(s1, q, strategy="comem_comparing")
        p1 = r1.answers["better"].probabilities
        pa_1 = float(p1.get("A", 0.0))
        pb_1 = float(p1.get("B", 0.0))

        if not self.compare_twice:
            return pa_1 - pb_1

        s2 = format_compare_state(anchor, cand_b, cand_a)
        r2 = self.client.decide(s2, q, strategy="comem_comparing")
        p2 = r2.answers["better"].probabilities
        pa_2 = float(p2.get("B", 0.0))  # cand_a ora in posizione B
        pb_2 = float(p2.get("A", 0.0))
        return (pa_1 + pa_2) - (pb_1 + pb_2)

    def pairwise_rank(
        self,
        candidate_list: CandidateList,
        *,
        mode: Literal["all", "bubble", "knockout"] = "bubble",
        top_k: int = 4,
    ) -> tuple[list[int], list[float]]:
        """Replica l'algoritmo di sorting di tshu-w/ComEM, src/comparing.py."""
        cands = candidate_list.candidates
        n = len(cands)
        if n <= 1:
            return list(range(n)), [1.0] * n

        indexes = list(range(n))
        scores = [0.0] * n

        if mode == "all":
            for i in range(n):
                for j in range(i + 1, n):
                    diff = self.compare_pair(candidate_list.anchor, cands[i], cands[j])
                    if diff > 0:
                        scores[i] += diff
                    elif diff < 0:
                        scores[j] += -diff
            indexes = sorted(range(n), key=lambda idx: (-scores[idx], cands[idx].record_id))
        elif mode == "bubble":
            limit = min(top_k, n)
            for i in range(limit):
                for j in range(n - 1, i, -1):
                    diff = self.compare_pair(
                        candidate_list.anchor, cands[indexes[j]], cands[indexes[j - 1]]
                    )
                    if diff > 0:
                        indexes[j], indexes[j - 1] = indexes[j - 1], indexes[j]
            for rank, idx in enumerate(indexes):
                scores[idx] = round(1.0 - (rank / max(1, n)), 4)
        elif mode == "knockout":
            pool = list(indexes)
            while len(pool) > max(1, top_k):
                winners: list[int] = []
                for i in range(0, len(pool), 2):
                    if i + 1 < len(pool):
                        diff = self.compare_pair(
                            candidate_list.anchor, cands[pool[i]], cands[pool[i + 1]]
                        )
                        winners.append(pool[i] if diff >= 0 else pool[i + 1])
                    else:
                        winners.append(pool[i])
                pool = winners
            remaining = [i for i in indexes if i not in pool]
            indexes = pool + remaining
            for rank, idx in enumerate(indexes):
                scores[idx] = round(1.0 - (rank / max(1, n)), 4)
        else:
            raise ValueError(f"Modalita' comparing non supportata: {mode}")

        return indexes, scores


class SystemOneSelectingStrategy:
    """Selecting globale con System One: supporta `one_to_one` e `one_to_many`."""

    def __init__(
        self,
        client: ResilientDecisionClient,
        *,
        cardinality_mode: Literal["one_to_one", "one_to_many"] = "one_to_one",
        multi_threshold: float = 0.5,
    ) -> None:
        self.client = client
        self.cardinality_mode = cardinality_mode
        self.multi_threshold = multi_threshold

    def select(
        self, anchor: EntityRecord, candidates: list[EntityRecord] | tuple[EntityRecord, ...]
    ) -> list[tuple[int, float]]:
        """Restituisce per ogni candidato `(match_0_1, probabilita')`."""
        if not candidates:
            return []
        state = format_selection_state(anchor, candidates)

        if self.cardinality_mode == "one_to_one":
            question = {"selected": build_selecting_question(candidates)}
            resp = self.client.decide(state, question, strategy="comem_selecting_1to1")
            ans = resp.answers["selected"]
            chosen = int(ans.choice) if str(ans.choice).isdigit() else 0
            probs = ans.probabilities or {}
            results: list[tuple[int, float]] = []
            for idx in range(1, len(candidates) + 1):
                prob = float(probs.get(str(idx), 0.0))
                results.append((1 if chosen == idx else 0, prob))
            return results

        if self.cardinality_mode == "one_to_many":
            # Miglioramento chiave: valuta tutti i candidati nel medesimo contesto condiviso
            # con k domande Noul parallele in un SOLO forward pass, superando il vincolo 1-a-1.
            questions = build_multi_selecting_questions(candidates)
            resp = self.client.decide(state, questions, strategy="comem_selecting_1toN")
            results = []
            for idx in range(1, len(candidates) + 1):
                prob = float(resp.answers[f"match_{idx}"].noul)
                results.append((1 if prob >= self.multi_threshold else 0, prob))
            return results

        raise ValueError(f"cardinality_mode non supportato: {self.cardinality_mode}")


class GenerativeComEMStrategy:
    """Strategia ComEM su LLM generativo via LangChain (es. Gemma 4 31B su Google AI Studio)."""

    def __init__(
        self,
        client: ResilientChatClient,
        *,
        cardinality_mode: Literal["one_to_one", "one_to_many"] = "one_to_one",
    ) -> None:
        self.client = client
        self.cardinality_mode = cardinality_mode

    def match_pair(self, anchor: EntityRecord, candidate: EntityRecord) -> tuple[int, float]:
        prompt = MATCHING_TEMPLATE.render(
            record_left=anchor.to_comem_text(),
            record_right=candidate.to_comem_text(),
        )
        reply = self.client.generate(
            prompt, strategy="comem_gen_matching", prompt_id="comem_match_v1"
        )
        prob = parse_yes_no(reply)
        return (1 if prob >= 0.5 else 0), prob

    def select(
        self, anchor: EntityRecord, candidates: list[EntityRecord] | tuple[EntityRecord, ...]
    ) -> list[tuple[int, float]]:
        if not candidates:
            return []
        cand_texts = [c.to_comem_text() for c in candidates]
        if self.cardinality_mode == "one_to_one":
            prompt = SELECTING_TEMPLATE.render(
                anchor=anchor.to_comem_text(),
                candidates=cand_texts,
            )
            reply = self.client.generate(
                prompt, strategy="comem_gen_selecting_1to1", prompt_id="comem_select_1to1_v1"
            )
            chosen = parse_selection_index(reply, len(candidates))
            return [
                (1 if chosen == idx else 0, 1.0 if chosen == idx else 0.0)
                for idx in range(1, len(candidates) + 1)
            ]

        if self.cardinality_mode == "one_to_many":
            prompt = MULTI_SELECTING_TEMPLATE.render(
                anchor=anchor.to_comem_text(),
                candidates=cand_texts,
            )
            reply = self.client.generate(
                prompt, strategy="comem_gen_selecting_1toN", prompt_id="comem_select_1toN_v1"
            )
            chosen_set = parse_multi_selection_indices(reply, len(candidates))
            return [
                (1 if idx in chosen_set else 0, 1.0 if idx in chosen_set else 0.0)
                for idx in range(1, len(candidates) + 1)
            ]

        raise ValueError(f"cardinality_mode non supportato: {self.cardinality_mode}")
