"""CLI principale per eseguire la Fase 3 (Record Linkage) e scrivere dati/3_integrati/."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

from record_linkage.blocking import TokenTrigramTopKBlocker, YearDirectorBlocker
from record_linkage.clustering import EntityClusterResolver
from record_linkage.controller import RecordLinkageController
from record_linkage.io import AlignedCsvRepository, LinkageOutputWriter
from record_linkage.matching import RuleBasedMatcher
from record_linkage.matching.comem import COMEM_PRESETS, ComEMMatcher
from record_linkage.models import ModelFactory


def _build_blocker(name: str, top_n: int):
    if name == "anno_regia":
        return YearDirectorBlocker()
    if name == "token_trigram_topk":
        return TokenTrigramTopKBlocker(top_n=top_n)
    raise ValueError(f"Blocking sconosciuto: {name}")


def _build_matcher(
    name: str,
    *,
    threshold: float,
    top_k: int,
    no_auto_bootstrap: bool,
    telemetry_path: Path | None,
):
    if name == "regole":
        return RuleBasedMatcher(threshold=threshold)
    factory = ModelFactory(telemetry_path=telemetry_path)
    return ComEMMatcher.from_preset(
        name,
        factory,
        top_k=top_k,
        match_threshold=threshold,
        auto_bootstrap_clef=not no_auto_bootstrap,
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="[%(levelname)s] %(message)s")
    base_dir = Path(__file__).resolve().parent
    project_root = base_dir.parent

    parser = argparse.ArgumentParser(description="Esegue la pipeline di Record Linkage (Fase 3).")
    parser.add_argument(
        "--aligned-dir",
        type=Path,
        default=project_root / "dati" / "2_allineati",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=project_root / "dati" / "3_integrati",
    )
    parser.add_argument(
        "--blocking",
        choices=("anno_regia", "token_trigram_topk"),
        default="token_trigram_topk",
    )
    parser.add_argument(
        "--metodo",
        choices=("regole", *COMEM_PRESETS),
        default="regole",
    )
    parser.add_argument("--top-n", type=int, default=10, help="Candidati per anchor dal blocking.")
    parser.add_argument("--top-k", type=int, default=4, help="Candidati mantenuti per ComEM Stage 2.")
    parser.add_argument("--threshold", type=float, default=0.72, help="Soglia match.")
    parser.add_argument(
        "--relaxed-clustering",
        action="store_true",
        help="Supera il vincolo <=1 record per sorgente nel clustering finale.",
    )
    parser.add_argument(
        "--no-auto-bootstrap",
        action="store_true",
        help="Non avvia automaticamente il bootstrap GGUF/Ollama di clef-flash.",
    )
    parser.add_argument(
        "--telemetry-path",
        type=Path,
        default=base_dir / ".cache" / "decision_telemetry.jsonl",
    )
    args = parser.parse_args()

    controller = RecordLinkageController(
        repository=AlignedCsvRepository(args.aligned_dir),
        blocker=_build_blocker(args.blocking, args.top_n),
        matcher=_build_matcher(
            args.metodo,
            threshold=args.threshold,
            top_k=args.top_k,
            no_auto_bootstrap=args.no_auto_bootstrap,
            telemetry_path=args.telemetry_path,
        ),
        resolver=EntityClusterResolver(strict_one_per_source=not args.relaxed_clustering),
        writer=LinkageOutputWriter(args.output_dir),
        top_n_candidates=args.top_n,
    )
    summary = controller.run()
    print(
        f"Record linkage completato:\n"
        f"  sorgenti:     {summary.sources}\n"
        f"  blocking:     {summary.blocking_strategy} ({summary.candidate_pairs} coppie)\n"
        f"  metodo:       {summary.matching_method} ({summary.positive_matches} match positivi)\n"
        f"  entita':      {summary.entities_count} (conflitti clustering: {summary.conflicts_count})\n"
        f"  file scritti: {[str(p) for p in summary.written_files.values()]}"
    )


if __name__ == "__main__":
    main()
