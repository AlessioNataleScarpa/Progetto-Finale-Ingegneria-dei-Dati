"""Test end-to-end dell'intera pipeline Fase 3 (caricamento -> linkage -> sampling -> valutazione)."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from record_linkage.blocking import TokenTrigramTopKBlocker, YearDirectorBlocker
from record_linkage.clustering import EntityClusterResolver
from record_linkage.controller import RecordLinkageController
from record_linkage.domain import SCHEMA_MEDIATO_COLUMNS
from record_linkage.evaluation import AnnotationSampler, EvaluationSuite
from record_linkage.io import AlignedCsvRepository, LinkageOutputWriter
from record_linkage.matching import RuleBasedMatcher
from record_linkage.matching.comem import ComEMMatcher
from record_linkage.models import FakeDecisionModel, ResilientDecisionClient, TelemetryStore


def _seed_aligned_dir(aligned_dir: Path) -> None:
    aligned_dir.mkdir(parents=True, exist_ok=True)
    headers = ["record_id", "url", *SCHEMA_MEDIATO_COLUMNS]

    cs_rows = [
        {
            "record_id": "comingsoon:1",
            "url": "https://cs/1",
            "titolo_it": "Le Ali della Libertà",
            "titolo_originale": "The Shawshank Redemption",
            "anno": "1994",
            "regia": "Frank Darabont",
            "durata_min": "135",
        },
        {
            "record_id": "comingsoon:2",
            "url": "https://cs/2",
            "titolo_it": "Psycho",
            "titolo_originale": "Psycho",
            "anno": "1960",
            "regia": "Alfred Hitchcock",
            "durata_min": "109",
        },
        {
            "record_id": "comingsoon:3",
            "url": "https://cs/3",
            "titolo_it": "Film Solo ComingSoon",
            "titolo_originale": "Solo CS",
            "anno": "2011",
            "regia": "Regista Uno",
        },
    ]
    mp_rows = [
        {
            "record_id": "movieplayer:10",
            "url": "https://mp/10",
            "titolo_it": "Le Ali della Libertà",
            "titolo_originale": "The Shawshank Redemption",
            "anno": "1994",
            "regia": "Frank Darabont",
            "durata_min": "142",
        },
        {
            "record_id": "movieplayer:20",
            "url": "https://mp/20",
            "titolo_it": "Psycho",
            "titolo_originale": "Psycho",
            "anno": "1998",
            "regia": "Gus Van Sant",
            "durata_min": "105",
        },
    ]
    for name, rows in (("comingsoon", cs_rows), ("movieplayer", mp_rows)):
        with (aligned_dir / f"allineati_{name}.csv").open("w", encoding="utf-8", newline="") as h:
            w = csv.DictWriter(h, fieldnames=headers)
            w.writeheader()
            w.writerows(rows)


def test_end_to_end_pipeline_sampling_and_evaluation(tmp_path: Path) -> None:
    aligned_dir = tmp_path / "allineati"
    out_dir = tmp_path / "integrati"
    ann_csv = tmp_path / "ann_coppie.csv"
    tel_path = tmp_path / "telemetry.jsonl"
    _seed_aligned_dir(aligned_dir)

    repo = AlignedCsvRepository(aligned_dir)
    records_by_source = repo.load_all()

    # 1. Run RuleBased baseline end-to-end
    ctrl_rules = RecordLinkageController(
        repository=repo,
        blocker=TokenTrigramTopKBlocker(top_n=5),
        matcher=RuleBasedMatcher(threshold=0.72),
        resolver=EntityClusterResolver(strict_one_per_source=True),
        writer=LinkageOutputWriter(out_dir / "regole"),
    )
    summary_rules = ctrl_rules.run()
    assert summary_rules.positive_matches == 1
    assert summary_rules.entities_count == 4  # 1 merged + 3 singletons

    # 2. Run ComEM System One end-to-end with FakeDecisionModel
    telemetry = TelemetryStore(tel_path)
    stage1 = ResilientDecisionClient(
        FakeDecisionModel(
            model="clef-flash-local",
            handler=lambda s, q: {
                "same": {
                    "type": "noul",
                    "noul": 0.95 if "Shawshank" in s.split("Record 2")[0] and "Shawshank" in s.split("Record 2")[1] else 0.05,
                }
            },
        ),
        telemetry=telemetry,
    )
    stage2 = ResilientDecisionClient(
        FakeDecisionModel(
            model="gemini-decision-2",
            handler=lambda s, q: {
                "selected": {
                    "type": "choice",
                    "choice": "1" if "Shawshank" in s and s.count("Shawshank") >= 2 else "0",
                    "probabilities": {"0": 0.1, "1": 0.9},
                    "confidence": 0.9,
                }
            },
        ),
        telemetry=telemetry,
    )
    ctrl_comem = RecordLinkageController(
        repository=repo,
        blocker=TokenTrigramTopKBlocker(top_n=5),
        matcher=ComEMMatcher(
            name="comem_system_one",
            stage1_client=stage1,
            stage2_decision_client=stage2,
            top_k=2,
        ),
        resolver=EntityClusterResolver(strict_one_per_source=True),
        writer=LinkageOutputWriter(out_dir / "comem"),
    )
    summary_comem = ctrl_comem.run()
    assert summary_comem.written_files["integrata"].exists()

    # 3. Generate annotation sample (match & annotatore MUST remain empty)
    pairs = TokenTrigramTopKBlocker(top_n=5).generate_pairs(records_by_source)
    sampler = AnnotationSampler(total_samples=10, hard_target=5, positive_target=3, seed=42)
    stats = sampler.write_sample(pairs, ann_csv)
    assert stats["total"] >= 2
    with ann_csv.open("r", encoding="utf-8", newline="") as h:
        rows = list(csv.DictReader(h))
    assert all(r["match"] == "" and r["annotatore"] == "" for r in rows)

    # Simulate user filling manual annotations
    for r in rows:
        pair_set = {r["record_id_a"], r["record_id_b"]}
        r["match"] = "1" if pair_set == {"comingsoon:1", "movieplayer:10"} else "0"
        r["annotatore"] = "utente_test"
    with ann_csv.open("w", encoding="utf-8", newline="") as h:
        w = csv.DictWriter(h, fieldnames=["record_id_a", "record_id_b", "match", "difficile", "annotatore"])
        w.writeheader()
        w.writerows(rows)

    # 4. Evaluate Blocking, Matching, and Telemetry
    suite = EvaluationSuite()
    anns, total = suite.load_annotations(ann_csv)
    assert len(anns) == total
    b_res = suite.evaluate_blocking(
        [YearDirectorBlocker(), TokenTrigramTopKBlocker(top_n=5)],
        records_by_source,
        anns,
    )
    assert len(b_res) == 2
    assert all(m.pair_completeness == pytest.approx(1.0) for m in b_res)

    merged_decs = {
        **suite.load_decisions_csv(out_dir / "regole" / "coppie.csv"),
        **suite.load_decisions_csv(out_dir / "comem" / "coppie.csv"),
    }
    m_res = suite.evaluate_matching(merged_decs, anns)
    regole_all = next(m for m in m_res if m.method == "regole" and m.subset == "all")
    assert regole_all.f1 == pytest.approx(1.0)

    tel_rows = suite.summarize_telemetry(tel_path)
    assert len(tel_rows) >= 1
    assert all(r.output_tokens == 0 for r in tel_rows)
