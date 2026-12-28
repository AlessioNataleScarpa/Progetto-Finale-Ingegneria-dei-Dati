"""Unit test per Modello di Dominio e AlignedCsvRepository (Fase 1)."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from record_linkage.domain import (
    SCHEMA_MEDIATO_COLUMNS,
    CandidateList,
    CandidatePair,
    EntityCluster,
    EntityRecord,
    MatchDecision,
    SchemaValidationError,
    normalize_text,
)
from record_linkage.io import AlignedCsvRepository


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def test_normalize_text_strips_accents_and_punctuation() -> None:
    assert normalize_text("Le Ali della Libertà!") == "le ali della liberta"
    assert normalize_text("  Star Wars: Episode III - Revenge  ") == "star wars episode iii revenge"
    assert normalize_text("") == ""


def test_entity_record_behavior_and_validation() -> None:
    rec = EntityRecord(
        record_id="ComingSoon:1243",
        url="https://example.com/1243",
        values={
            "titolo_it": "Le Ali della Libertà",
            "titolo_originale": "The Shawshank Redemption",
            "anno": "1994",
            "regia": "Frank Darabont",
            "cast": "Tim Robbins|Morgan Freeman|Bob Gunton|William Sadler|Clancy Brown|Extra Actor",
            "durata_min": "135",
            "generi": "Drammatico",
            "budget_usd": "0",  # kept as clean string if present; null markers cleared
        },
    )
    assert rec.source == "comingsoon"
    assert rec.local_id == "1243"
    assert rec.year_int() == 1994
    assert rec.duration_int() == 135
    assert rec.all_titles() == ["Le Ali della Libertà", "The Shawshank Redemption"]
    assert len(rec.cast_names(limit=5)) == 5
    text = rec.to_comem_text()
    assert "Title IT: Le Ali della Libertà" in text
    assert "Original Title: The Shawshank Redemption" in text
    assert "Extra Actor" not in text

    with pytest.raises(SchemaValidationError):
        EntityRecord(record_id="senza_due_punti")
    with pytest.raises(SchemaValidationError):
        EntityRecord(record_id="comingsoon:")


def test_candidate_pair_and_list_invariants() -> None:
    a = EntityRecord("comingsoon:1", {"titolo_it": "Inception", "anno": "2010"})
    b = EntityRecord("movieplayer:2", {"titolo_it": "Inception", "anno": "2010"})
    a2 = EntityRecord("comingsoon:3", {"titolo_it": "Inception 2", "anno": "2010"})

    pair = CandidatePair(a, b, blocking="anno_regia")
    assert pair.canonical_key == ("comingsoon:1", "movieplayer:2")

    with pytest.raises(SchemaValidationError):
        CandidatePair(a, a, blocking="b1")
    with pytest.raises(SchemaValidationError):
        CandidatePair(a, a2, blocking="b1")

    allowed = CandidatePair(a, a2, blocking="b1", allow_same_source=True)
    assert allowed.record_id_a == "comingsoon:1"

    clist = CandidateList(anchor=a, candidates=(b, a2), blocking="b2", scores=(0.9, 0.4))
    top1 = clist.top_k(1)
    assert len(top1.candidates) == 1
    assert top1.scores == (0.9,)


def test_match_decision_and_cluster_invariants() -> None:
    d = MatchDecision("comingsoon:1", "movieplayer:2", "b1", "regole", 0.931234, 1)
    assert d.to_csv_row()["punteggio"] == "0.9312"

    with pytest.raises(SchemaValidationError):
        MatchDecision("a:1", "b:2", "b1", "regole", 1.5, 1)
    with pytest.raises(SchemaValidationError):
        MatchDecision("a:1", "b:2", "b1", "regole", 0.5, 2)

    r1 = EntityRecord("comingsoon:1", {"titolo_it": "Inception"})
    r2 = EntityRecord("movieplayer:2", {"titolo_it": "Inception"})
    r3 = EntityRecord("comingsoon:3", {"titolo_it": "Inception"})

    c_ok = EntityCluster("F0001", (r1, r2))
    assert not c_ok.has_source_conflict()
    assert c_ok.sources() == ["comingsoon", "movieplayer"]

    c_conflict = EntityCluster("F0002", (r1, r2, r3))
    assert c_conflict.has_source_conflict()


def test_repository_loads_valid_csvs(tmp_path: Path) -> None:
    headers = ["record_id", "url", *SCHEMA_MEDIATO_COLUMNS]
    _write_csv(
        tmp_path / "allineati_comingsoon.csv",
        headers,
        [
            {
                "record_id": "comingsoon:10",
                "url": "https://cs/10",
                "titolo_it": "Matrix",
                "titolo_originale": "The Matrix",
                "anno": "1999",
                "regia": "Wachowski",
                "durata_min": "136",
            }
        ],
    )
    _write_csv(
        tmp_path / "allineati_movieplayer.csv",
        headers,
        [
            {
                "record_id": "movieplayer:20",
                "url": "https://mp/20",
                "titolo_it": "Matrix",
                "titolo_originale": "The Matrix",
                "anno": "1999",
                "regia": "Wachowski",
                "durata_min": "136",
            }
        ],
    )

    repo = AlignedCsvRepository(tmp_path)
    grouped = repo.load_all()
    assert sorted(grouped.keys()) == ["comingsoon", "movieplayer"]
    assert len(repo.load_all_flat()) == 2


def test_repository_fail_fast_errors(tmp_path: Path) -> None:
    # Missing directory
    with pytest.raises(SchemaValidationError):
        AlignedCsvRepository(tmp_path / "missing").load_all()

    # Empty directory
    with pytest.raises(SchemaValidationError):
        AlignedCsvRepository(tmp_path).load_all()

    # Missing record_id
    bad_dir = tmp_path / "bad_header"
    bad_dir.mkdir()
    _write_csv(bad_dir / "allineati_kaggle.csv", ["titolo_en", "anno"], [{"titolo_en": "X", "anno": "2000"}])
    with pytest.raises(SchemaValidationError):
        AlignedCsvRepository(bad_dir).load_all()

    # Duplicate record_id
    dup_dir = tmp_path / "dup"
    dup_dir.mkdir()
    _write_csv(
        dup_dir / "allineati_kaggle.csv",
        ["record_id", "titolo_en"],
        [{"record_id": "kaggle:1", "titolo_en": "A"}, {"record_id": "kaggle:1", "titolo_en": "B"}],
    )
    with pytest.raises(SchemaValidationError):
        AlignedCsvRepository(dup_dir).load_all()

    # Source mismatch with filename
    mis_dir = tmp_path / "mismatch"
    mis_dir.mkdir()
    _write_csv(
        mis_dir / "allineati_kaggle.csv",
        ["record_id", "titolo_en"],
        [{"record_id": "comingsoon:1", "titolo_en": "A"}],
    )
    with pytest.raises(SchemaValidationError):
        AlignedCsvRepository(mis_dir).load_all()
