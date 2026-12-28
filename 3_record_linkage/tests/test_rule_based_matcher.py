"""Unit test per la baseline non-LLM RuleBasedMatcher (Fase 4)."""

from __future__ import annotations

from record_linkage.domain import CandidatePair, EntityRecord
from record_linkage.matching import RuleBasedMatcher


def test_rule_based_exact_and_year_plus_one_match() -> None:
    a = EntityRecord(
        "comingsoon:1243",
        {
            "titolo_it": "Le Ali della Libertà",
            "titolo_originale": "The Shawshank Redemption",
            "anno": "1994",
            "regia": "Frank Darabont",
            "cast": "Tim Robbins|Morgan Freeman|Bob Gunton",
            "durata_min": "135",
        },
    )
    b = EntityRecord(
        "movieplayer:299",
        {
            "titolo_it": "Le Ali della Libertà",
            "titolo_originale": "The Shawshank Redemption",
            "anno": "1995",
            "regia": "Frank Darabont",
            "cast": "Tim Robbins|Morgan Freeman|William Sadler",
            "durata_min": "142",
        },
    )
    matcher = RuleBasedMatcher()
    decisions = matcher.match_pairs([CandidatePair(a, b, blocking="anno_regia")])
    assert decisions[0].match == 1
    assert decisions[0].punteggio >= 0.80


def test_rule_based_rejects_remake_hard_negative() -> None:
    a = EntityRecord(
        "comingsoon:10",
        {
            "titolo_it": "Psycho",
            "titolo_originale": "Psycho",
            "anno": "1960",
            "regia": "Alfred Hitchcock",
            "cast": "Anthony Perkins|Janet Leigh",
            "durata_min": "109",
        },
    )
    b = EntityRecord(
        "movieplayer:20",
        {
            "titolo_it": "Psycho",
            "titolo_originale": "Psycho",
            "anno": "1998",
            "regia": "Gus Van Sant",
            "cast": "Vince Vaughn|Anne Heche",
            "durata_min": "105",
        },
    )
    matcher = RuleBasedMatcher(threshold=0.72)
    decisions = matcher.match_pairs([CandidatePair(a, b, blocking="token_trigram_topk")])
    assert decisions[0].match == 0
    assert decisions[0].punteggio < 0.72


def test_rule_based_handles_cross_lingual_and_missing_fields() -> None:
    a = EntityRecord(
        "comingsoon:50",
        {
            "titolo_it": "La città incantata",
            "titolo_originale": "Spirited Away",
            "anno": "2001",
            "regia": "Hayao Miyazaki",
        },
    )
    b = EntityRecord(
        "kaggle:129",
        {
            "titolo_en": "Spirited Away",
            "anno": "2001",
            "regia": "H. Miyazaki",
            "durata_min": "125",  # missing on A, should not penalize
        },
    )
    matcher = RuleBasedMatcher()
    decisions = matcher.match_pairs([CandidatePair(a, b, blocking="token_trigram_topk")])
    assert decisions[0].match == 1
    assert decisions[0].details["sim_runtime"] is None
