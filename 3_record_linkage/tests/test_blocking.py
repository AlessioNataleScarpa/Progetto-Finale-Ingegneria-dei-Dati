"""Unit test per le strategie di blocking e il calcolo di PC e RR (Fase 3)."""

from __future__ import annotations

import pytest

from record_linkage.blocking import (
    BlockingEvaluator,
    TokenTrigramTopKBlocker,
    YearDirectorBlocker,
)
from record_linkage.domain import EntityRecord


def _sample_records() -> dict[str, list[EntityRecord]]:
    comingsoon = [
        EntityRecord(
            "comingsoon:1",
            {
                "titolo_it": "Le Ali della Libertà",
                "titolo_originale": "The Shawshank Redemption",
                "anno": "1994",
                "regia": "Frank Darabont",
            },
        ),
        EntityRecord(
            "comingsoon:2",
            {
                "titolo_it": "La città incantata",
                "titolo_originale": "Sen to Chihiro no kamikakushi",
                "anno": "2001",
                "regia": "Hayao Miyazaki",
            },
        ),
        EntityRecord(
            "comingsoon:3",
            {
                "titolo_it": "Psycho",
                "titolo_originale": "Psycho",
                "anno": "1960",
                "regia": "Alfred Hitchcock",
            },
        ),
        EntityRecord(
            "comingsoon:4",
            {
                "titolo_it": "Film Senza Anno",
                "titolo_originale": "Movie Without Year",
                "anno": "",
                "regia": "Mario Rossi",
            },
        ),
    ]
    movieplayer = [
        EntityRecord(
            "movieplayer:10",
            {
                "titolo_it": "Le Ali della Libertà",
                "titolo_originale": "The Shawshank Redemption",
                "anno": "1995",  # +1 year tolerance
                "regia": "Frank Darabont",
            },
        ),
        EntityRecord(
            "movieplayer:20",
            {
                "titolo_it": "Spirited Away",
                "titolo_originale": "Spirited Away",
                "titolo_en": "Spirited Away",
                "anno": "2001",
                "regia": "Hayao Miyazaki",
            },
        ),
        EntityRecord(
            "movieplayer:30",
            {
                "titolo_it": "Psycho",
                "titolo_originale": "Psycho",
                "anno": "1998",
                "regia": "Gus Van Sant",
            },
        ),
        EntityRecord(
            "movieplayer:40",
            {
                "titolo_it": "Altro Film",
                "titolo_originale": "Completely Different",
                "anno": "2020",
                "regia": "Luigi Bianchi",
            },
        ),
    ]
    return {"comingsoon": comingsoon, "movieplayer": movieplayer}


def test_year_director_blocker_cross_source_and_year_tolerance() -> None:
    recs = _sample_records()
    blocker = YearDirectorBlocker(year_tolerance=1)
    pairs = blocker.generate_pairs(recs)
    keys = {p.canonical_key for p in pairs}

    # Same film with +1 year difference is caught
    assert ("comingsoon:1", "movieplayer:10") in keys
    # Cross-lingual film caught via shared director + year
    assert ("comingsoon:2", "movieplayer:20") in keys
    # Unrelated movie excluded
    assert ("comingsoon:1", "movieplayer:40") not in keys
    # Only cross-source pairs
    assert all(p.record_a.source != p.record_b.source for p in pairs)


def test_token_trigram_topk_blocker_catches_cross_lingual_and_builds_lists() -> None:
    recs = _sample_records()
    blocker = TokenTrigramTopKBlocker(top_n=3, min_score=0.05)
    pairs = blocker.generate_pairs(recs)
    keys = {p.canonical_key for p in pairs}

    assert ("comingsoon:1", "movieplayer:10") in keys
    assert ("comingsoon:2", "movieplayer:20") in keys

    lists = blocker.generate_candidate_lists(recs, top_n=2)
    assert len(lists) > 0
    assert all(len(cl.candidates) <= 2 for cl in lists)
    assert all(cl.anchor.source != c.source for cl in lists for c in cl.candidates)


def test_blocking_evaluator_exact_pc_and_rr() -> None:
    recs = _sample_records()
    positives = [("comingsoon:1", "movieplayer:10"), ("comingsoon:2", "movieplayer:20")]
    evaluator = BlockingEvaluator()

    b1 = evaluator.evaluate(YearDirectorBlocker(), recs, positives)
    assert b1.total_possible_pairs == 16
    assert b1.true_positives_found == 2
    assert b1.pair_completeness == pytest.approx(1.0)
    assert 0.0 < b1.reduction_ratio < 1.0

    b2 = evaluator.evaluate(TokenTrigramTopKBlocker(top_n=2), recs, positives)
    assert b2.total_possible_pairs == 16
    assert b2.pair_completeness == pytest.approx(1.0)
    assert b2.elapsed_ms >= 0.0
