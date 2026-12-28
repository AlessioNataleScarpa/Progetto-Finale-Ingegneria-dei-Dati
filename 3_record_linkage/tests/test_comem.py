"""Unit test per ComEM potenziato (System One, 1-to-N, Comparing, Gemma 4 31B)."""

from __future__ import annotations

import pytest

from record_linkage.domain import CandidateList, CandidatePair, EntityRecord
from record_linkage.matching.comem import (
    ComEMMatcher,
    SystemOneComparingStrategy,
    SystemOneMatchingStrategy,
    SystemOneSelectingStrategy,
)
from record_linkage.models import (
    FakeChatModel,
    FakeDecisionModel,
    ResilientChatClient,
    ResilientDecisionClient,
)


def _build_fixture() -> CandidateList:
    anchor = EntityRecord(
        "comingsoon:1",
        {"titolo_it": "Inception", "anno": "2010", "regia": "Christopher Nolan"},
    )
    c1 = EntityRecord(
        "movieplayer:10",
        {"titolo_it": "Interstellar", "anno": "2014", "regia": "Christopher Nolan"},
    )
    c2 = EntityRecord(
        "movieplayer:20",
        {"titolo_it": "Inception", "anno": "2010", "regia": "Christopher Nolan"},
    )
    c3 = EntityRecord(
        "kaggle:30",
        {"titolo_en": "Inception", "anno": "2010", "regia": "Christopher Nolan"},
    )
    return CandidateList(anchor=anchor, candidates=(c1, c2, c3), blocking="token_trigram_topk")


def test_systemone_matching_ranks_by_calibrated_probability() -> None:
    def handler(state, questions):
        p = 0.96 if "Inception" in state.split("Record 2")[1] else 0.12
        return {"same": {"type": "noul", "noul": p}}

    client = ResilientDecisionClient(FakeDecisionModel(handler=handler))
    strategy = SystemOneMatchingStrategy(client)
    idxs, scores = strategy.pointwise_rank(_build_fixture())
    assert scores[1] == pytest.approx(0.96)
    assert scores[0] == pytest.approx(0.12)
    assert idxs[0] in (1, 2)
    assert idxs[-1] == 0


def test_systemone_comparing_bubble_sort_with_swap() -> None:
    def handler(state, questions):
        parts = state.split("Record B:")
        a_has_inc = "Inception" in parts[0].split("Record A:")[1]
        b_has_inc = "Inception" in parts[1]
        if a_has_inc and not b_has_inc:
            probs = {"A": 0.9, "B": 0.1}
            choice = "A"
        elif b_has_inc and not a_has_inc:
            probs = {"A": 0.1, "B": 0.9}
            choice = "B"
        else:
            probs = {"A": 0.5, "B": 0.5}
            choice = "A"
        return {"better": {"type": "choice", "choice": choice, "probabilities": probs, "confidence": 0.8}}

    client = ResilientDecisionClient(FakeDecisionModel(handler=handler))
    comparer = SystemOneComparingStrategy(client, compare_twice=True)
    idxs, _ = comparer.pairwise_rank(_build_fixture(), mode="bubble", top_k=2)
    assert idxs[0] in (1, 2)
    assert idxs[-1] == 0


def test_systemone_selecting_one_to_one_and_one_to_many() -> None:
    clist = _build_fixture()

    # 1-to-1 selects single index [2]
    def handler_1to1(state, questions):
        return {
            "selected": {
                "type": "choice",
                "choice": "2",
                "probabilities": {"0": 0.02, "1": 0.03, "2": 0.70, "3": 0.25},
                "confidence": 0.70,
            }
        }

    s1 = SystemOneSelectingStrategy(
        ResilientDecisionClient(FakeDecisionModel(handler=handler_1to1)),
        cardinality_mode="one_to_one",
    )
    out1 = s1.select(clist.anchor, clist.candidates)
    assert [m for m, _ in out1] == [0, 1, 0]

    # 1-to-many evaluates ALL candidates in ONE single forward pass (multi-Noul)
    fake_multi = FakeDecisionModel(
        handler=lambda state, qs: {
            "match_1": {"type": "noul", "noul": 0.05},
            "match_2": {"type": "noul", "noul": 0.94},
            "match_3": {"type": "noul", "noul": 0.91},
        }
    )
    s_multi = SystemOneSelectingStrategy(
        ResilientDecisionClient(fake_multi),
        cardinality_mode="one_to_many",
        multi_threshold=0.5,
    )
    out_m = s_multi.select(clist.anchor, clist.candidates)
    assert [m for m, _ in out_m] == [0, 1, 1]
    assert len(fake_multi.calls) == 1  # single forward pass!


def test_comem_2stage_system_one_and_gemma_4_31b() -> None:
    clist = _build_fixture()

    # Stage 1 scores Inception high, Interstellar low
    stage1 = ResilientDecisionClient(
        FakeDecisionModel(
            model="clef-flash",
            handler=lambda s, q: {
                "same": {"type": "noul", "noul": 0.92 if "Inception" in s.split("Record 2")[1] else 0.10}
            },
        )
    )
    # Stage 2 (System One 1-to-N) keeps both matching Inception records in top-2
    stage2_sys1 = ResilientDecisionClient(
        FakeDecisionModel(
            model="gemini-decision-2",
            handler=lambda s, q: {
                f"match_{i}": {"type": "noul", "noul": 0.95}
                for i in range(1, len(q) + 1)
            },
        )
    )
    comem_multi = ComEMMatcher(
        name="comem_system_one_multi",
        stage1_client=stage1,
        stage2_decision_client=stage2_sys1,
        ranking_strategy="matching",
        cardinality_mode="one_to_many",
        top_k=2,
    )
    decs = comem_multi.match_candidate_lists([clist])
    matched_ids = {d.record_id_b for d in decs if d.match == 1}
    assert matched_ids == {"movieplayer:20", "kaggle:30"}

    # Stage 2 (Generative Gemma 4 31B multi-select)
    gemma = ResilientChatClient(
        FakeChatModel(model_name="gemma-4-31b-it", handler=lambda p: "[1, 2]"),
        model_name="gemma-4-31b-it",
    )
    comem_gen = ComEMMatcher(
        name="comem_gemma_4_31b_multi",
        stage1_client=stage1,
        stage2_chat_client=gemma,
        ranking_strategy="matching",
        cardinality_mode="one_to_many",
        top_k=2,
    )
    pairs = [CandidatePair(clist.anchor, c, blocking="b2") for c in clist.candidates]
    decs_gen = comem_gen.match_pairs(pairs)
    matched_gen = {d.record_id_b for d in decs_gen if d.match == 1}
    assert matched_gen == {"movieplayer:20", "kaggle:30"}
