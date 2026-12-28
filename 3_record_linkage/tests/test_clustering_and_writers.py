"""Unit test per EntityClusterResolver e LinkageOutputWriter (Fase 6)."""

from __future__ import annotations

import csv
from pathlib import Path

from record_linkage.clustering import EntityClusterResolver
from record_linkage.domain import EntityRecord, MatchDecision
from record_linkage.io import LinkageOutputWriter


def test_cluster_resolver_transitive_3_sources_and_single_source() -> None:
    r_k = EntityRecord("kaggle:278", {"titolo_en": "The Shawshank Redemption", "durata_min": "142"})
    r_cs = EntityRecord("comingsoon:1243", {"titolo_it": "Le Ali della Libertà", "durata_min": "135"})
    r_mp = EntityRecord("movieplayer:299", {"titolo_it": "Le Ali della Libertà", "durata_min": "142"})
    r_solo = EntityRecord("comingsoon:9999", {"titolo_it": "Film Unico", "anno": "2010"})

    decs = [
        MatchDecision("comingsoon:1243", "movieplayer:299", "b1", "regole", 0.93, 1),
        MatchDecision("kaggle:278", "movieplayer:299", "b2", "regole", 0.91, 1),
    ]
    res = EntityClusterResolver(strict_one_per_source=True).resolve([r_k, r_cs, r_mp, r_solo], decs)
    assert len(res.conflicts) == 0
    assert len(res.clusters) == 2

    sizes = sorted(len(c.records) for c in res.clusters)
    assert sizes == [1, 3]


def test_cluster_resolver_strict_vs_relaxed_conflict() -> None:
    r1 = EntityRecord("comingsoon:1", {"titolo_it": "Dune", "durata_min": "137"})
    r2 = EntityRecord("movieplayer:10", {"titolo_it": "Dune", "durata_min": "137"})
    r3 = EntityRecord("movieplayer:20", {"titolo_it": "Dune Extended", "durata_min": "177"})

    decs = [
        MatchDecision("comingsoon:1", "movieplayer:10", "b1", "regole", 0.95, 1),
        MatchDecision("comingsoon:1", "movieplayer:20", "b1", "regole", 0.80, 1),
    ]
    strict_res = EntityClusterResolver(strict_one_per_source=True).resolve([r1, r2, r3], decs)
    assert len(strict_res.conflicts) == 1
    assert len(strict_res.clusters) == 2
    assert strict_res.conflicts[0].record_id_b == "movieplayer:20"

    relaxed_res = EntityClusterResolver(strict_one_per_source=False).resolve([r1, r2, r3], decs)
    assert len(relaxed_res.conflicts) == 0
    assert len(relaxed_res.clusters) == 1


def test_output_writer_no_data_fusion_and_exact_headers(tmp_path: Path) -> None:
    r_k = EntityRecord("kaggle:278", {"titolo_en": "The Shawshank Redemption", "durata_min": "142"})
    r_cs = EntityRecord("comingsoon:1243", {"titolo_it": "Le Ali della Libertà", "durata_min": "135"})
    decs = [MatchDecision("comingsoon:1243", "kaggle:278", "anno_regia", "regole", 0.93, 1)]
    res = EntityClusterResolver().resolve([r_k, r_cs], decs)

    writer = LinkageOutputWriter(tmp_path)
    paths = writer.write_all(decs, res.clusters, res.conflicts)
    assert paths["coppie"].exists()
    assert paths["entita"].exists()
    assert paths["integrata"].exists()
    assert not list(tmp_path.glob("*.tmp"))

    with paths["integrata"].open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 1
    row = rows[0]
    assert row["entity_id"] == "F0001"
    # Zero data fusion: both distinct values preserved under their source column
    assert row["durata_min__kaggle"] == "142"
    assert row["durata_min__comingsoon"] == "135"
    assert row["record_id__kaggle"] == "kaggle:278"
    assert row["record_id__comingsoon"] == "comingsoon:1243"
