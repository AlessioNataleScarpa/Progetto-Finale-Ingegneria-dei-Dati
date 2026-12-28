"""CLI di valutazione completa: Blocking (PC/RR), Matching (P/R/F1) e Costi (Slide 8)."""

from __future__ import annotations

import argparse
from pathlib import Path

from record_linkage.blocking import TokenTrigramTopKBlocker, YearDirectorBlocker
from record_linkage.evaluation import EvaluationSuite
from record_linkage.io import AlignedCsvRepository


def _print_table(headers: list[str], rows: list[list[str]]) -> None:
    widths = [len(h) for h in headers]
    for r in rows:
        for i, cell in enumerate(r):
            widths[i] = max(widths[i], len(cell))
    fmt = " | ".join(f"{{:<{w}}}" for w in widths)
    print(fmt.format(*headers))
    print("-+-".join("-" * w for w in widths))
    for r in rows:
        print(fmt.format(*r))


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    project_root = base_dir.parent

    parser = argparse.ArgumentParser(
        description="Valuta strategie di blocking, metodi di matching e costi Slide 8."
    )
    parser.add_argument(
        "--aligned-dir",
        type=Path,
        default=project_root / "dati" / "2_allineati",
    )
    parser.add_argument(
        "--annotations",
        type=Path,
        default=project_root / "dati" / "annotazioni" / "ann_coppie.csv",
    )
    parser.add_argument(
        "--coppie-csv",
        type=Path,
        nargs="+",
        default=[project_root / "dati" / "3_integrati" / "coppie.csv"],
        help="Uno o piu' file coppie.csv (baseline + ablazioni).",
    )
    parser.add_argument(
        "--telemetry",
        type=Path,
        default=base_dir / ".cache" / "decision_telemetry.jsonl",
    )
    args = parser.parse_args()

    suite = EvaluationSuite()
    annotations, total_rows = suite.load_annotations(args.annotations)
    print(f"Annotazioni caricate: {len(annotations)}/{total_rows} coppie compilate.")

    if not annotations:
        print(
            "Nessuna riga annotata trovata in ann_coppie.csv. "
            "Compila la colonna 'match' (0/1) e riesegui valuta.py."
        )
        return

    # 1. Valutazione Blocking
    records_by_source = AlignedCsvRepository(args.aligned_dir).load_all()
    b_metrics = suite.evaluate_blocking(
        [YearDirectorBlocker(), TokenTrigramTopKBlocker(top_n=10)],
        records_by_source,
        annotations,
    )
    print("\n=== Blocking (PC / RR) ===")
    _print_table(
        ["Strategia", "Coppie", "Possibili", "TP/Pos", "PC", "RR", "ms"],
        [
            [
                m.strategy,
                str(m.candidate_pairs),
                str(m.total_possible_pairs),
                f"{m.true_positives_found}/{m.total_true_positives}",
                f"{m.pair_completeness:.4f}",
                f"{m.reduction_ratio:.6f}",
                f"{m.elapsed_ms:.2f}",
            ]
            for m in b_metrics
        ],
    )

    # 2. Valutazione Matching (confronto baseline + ablazioni)
    merged: dict[str, list] = {}
    for p in args.coppie_csv:
        if not p.exists():
            print(f"[ATTENZIONE] File non trovato, ignorato: {p}")
            continue
        for method, decs in suite.load_decisions_csv(p).items():
            merged.setdefault(method, []).extend(decs)

    if merged:
        m_metrics = suite.evaluate_matching(merged, annotations)
        print("\n=== Matching (Precision / Recall / F1) ===")
        _print_table(
            ["Metodo", "Subset", "N", "TP", "FP", "FN", "TN", "P", "R", "F1"],
            [
                [
                    m.method,
                    m.subset,
                    str(m.evaluated_pairs),
                    str(m.tp),
                    str(m.fp),
                    str(m.fn),
                    str(m.tn),
                    f"{m.precision:.4f}",
                    f"{m.recall:.4f}",
                    f"{m.f1:.4f}",
                ]
                for m in m_metrics
            ],
        )

    # 3. Report costi e token (Slide 8)
    tel_rows = suite.summarize_telemetry(args.telemetry)
    if tel_rows:
        print("\n=== Costi & Telemetria Modelli (Slide 8) ===")
        _print_table(
            ["Modello", "Tipo", "Strategia", "Call", "Cache", "InTok", "OutTok", "ms", "USD"],
            [
                [
                    r.model,
                    r.model_type,
                    r.strategy,
                    str(r.calls),
                    str(r.cache_hits),
                    str(r.input_tokens),
                    str(r.output_tokens),
                    f"{r.total_latency_ms:.1f}",
                    f"{r.estimated_cost_usd:.6f}",
                ]
                for r in tel_rows
            ],
        )


if __name__ == "__main__":
    main()
