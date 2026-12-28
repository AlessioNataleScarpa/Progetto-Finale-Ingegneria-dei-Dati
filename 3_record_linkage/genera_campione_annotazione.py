"""CLI per generare il campione stratificato di >=220 coppie da annotare a mano."""

from __future__ import annotations

import argparse
from pathlib import Path

from record_linkage.blocking import TokenTrigramTopKBlocker, YearDirectorBlocker
from record_linkage.evaluation import AnnotationSampler, EvaluationSuite
from record_linkage.io import AlignedCsvRepository


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    project_root = base_dir.parent

    parser = argparse.ArgumentParser(
        description="Genera dati/annotazioni/ann_coppie.csv (match e annotatore lasciati vuoti)."
    )
    parser.add_argument(
        "--aligned-dir",
        type=Path,
        default=project_root / "dati" / "2_allineati",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=project_root / "dati" / "annotazioni" / "ann_coppie.csv",
    )
    parser.add_argument(
        "--secondary-coppie-csv",
        type=Path,
        default=None,
        help="File coppie.csv opzionale (es. ComEM) per includere coppie di disaccordo.",
    )
    parser.add_argument("--total", type=int, default=220)
    parser.add_argument("--hard-target", type=int, default=80)
    parser.add_argument("--positive-target", type=int, default=80)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    records_by_source = AlignedCsvRepository(args.aligned_dir).load_all()
    p1 = YearDirectorBlocker().generate_pairs(records_by_source)
    p2 = TokenTrigramTopKBlocker(top_n=10).generate_pairs(records_by_source)
    all_pairs = p1 + p2

    secondary_decs = None
    if args.secondary_coppie_csv and args.secondary_coppie_csv.exists():
        loaded = EvaluationSuite.load_decisions_csv(args.secondary_coppie_csv)
        secondary_decs = [d for decs in loaded.values() for d in decs]

    sampler = AnnotationSampler(
        total_samples=args.total,
        hard_target=args.hard_target,
        positive_target=args.positive_target,
        seed=args.seed,
    )
    stats = sampler.write_sample(
        all_pairs,
        args.output_csv,
        secondary_decisions=secondary_decs,
    )
    print(
        f"Campione annotazione scritto in {args.output_csv}: "
        f"{stats['total']} coppie (di cui {stats['hard']} marcate difficili=1).\n"
        f"File di supporto leggibile: {args.output_csv.with_name(args.output_csv.stem + '_contesto.csv')}"
    )


if __name__ == "__main__":
    main()
