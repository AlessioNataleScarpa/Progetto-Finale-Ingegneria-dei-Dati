"""Suite di valutazione per Blocking (PC/RR), Matching (P/R/F1) e costi (Slide 8)."""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from record_linkage.blocking.base import BlockingStrategy
from record_linkage.blocking.evaluator import BlockingEvaluator
from record_linkage.domain.errors import SchemaValidationError
from record_linkage.domain.models import (
    BlockingMetrics,
    EntityRecord,
    MatchDecision,
    MatchingMetrics,
)
from record_linkage.models.resilient_proxy import TelemetryStore


def _canon(a: str, b: str) -> tuple[str, str]:
    return (a, b) if a < b else (b, a)


@dataclass(frozen=True)
class AnnotatedPair:
    record_id_a: str
    record_id_b: str
    match: int
    difficile: int

    @property
    def canonical_key(self) -> tuple[str, str]:
        return _canon(self.record_id_a, self.record_id_b)


@dataclass(frozen=True)
class TelemetrySummaryRow:
    model: str
    model_type: str
    strategy: str
    calls: int
    cache_hits: int
    input_tokens: int
    output_tokens: int
    total_latency_ms: float
    estimated_cost_usd: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "model": self.model,
            "model_type": self.model_type,
            "strategy": self.strategy,
            "calls": self.calls,
            "cache_hits": self.cache_hits,
            "input_tokens": self.input_tokens,
            "output_tokens": self.output_tokens,
            "total_latency_ms": round(self.total_latency_ms, 2),
            "estimated_cost_usd": round(self.estimated_cost_usd, 6),
        }


class EvaluationSuite:
    """Calcola metriche ufficiali su `dati/annotazioni/ann_coppie.csv` e telemetria Slide 8."""

    @staticmethod
    def load_annotations(path: str | Path) -> tuple[list[AnnotatedPair], int]:
        """Carica solo le righe con `match` valorizzato (0/1). Restituisce `(annotate, totale)`."""
        csv_path = Path(path)
        if not csv_path.exists():
            raise SchemaValidationError(f"File annotazioni non trovato: {csv_path}")

        annotated: list[AnnotatedPair] = []
        total_rows = 0
        with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            required = {"record_id_a", "record_id_b", "match"}
            headers = set(reader.fieldnames or [])
            if not required.issubset(headers):
                raise SchemaValidationError(
                    f"Colonne mancanti in {csv_path.name}: richieste {sorted(required)}."
                )
            for line_no, row in enumerate(reader, start=2):
                total_rows += 1
                raw_match = (row.get("match") or "").strip()
                if raw_match == "":
                    continue
                if raw_match not in ("0", "1"):
                    raise SchemaValidationError(
                        f"Valore 'match' non valido in {csv_path.name}:{line_no}: '{raw_match}' (atteso 0 o 1)."
                    )
                raw_hard = (row.get("difficile") or "0").strip()
                annotated.append(
                    AnnotatedPair(
                        record_id_a=(row.get("record_id_a") or "").strip(),
                        record_id_b=(row.get("record_id_b") or "").strip(),
                        match=int(raw_match),
                        difficile=1 if raw_hard == "1" else 0,
                    )
                )
        return annotated, total_rows

    @staticmethod
    def load_decisions_csv(path: str | Path) -> dict[str, list[MatchDecision]]:
        """Carica decisioni da uno o piu' file `coppie.csv` raggruppandole per `metodo`."""
        csv_path = Path(path)
        if not csv_path.exists():
            raise SchemaValidationError(f"File decisioni non trovato: {csv_path}")
        by_method: dict[str, list[MatchDecision]] = defaultdict(list)
        with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                dec = MatchDecision(
                    record_id_a=(row["record_id_a"]).strip(),
                    record_id_b=(row["record_id_b"]).strip(),
                    blocking=(row.get("blocking") or "").strip(),
                    metodo=(row.get("metodo") or "").strip(),
                    punteggio=float(row.get("punteggio") or 0.0),
                    match=int(row.get("match") or 0),
                )
                by_method[dec.metodo].append(dec)
        return dict(by_method)

    def evaluate_blocking(
        self,
        strategies: list[BlockingStrategy],
        records_by_source: dict[str, list[EntityRecord]],
        annotations: list[AnnotatedPair],
    ) -> list[BlockingMetrics]:
        positives = [ann.canonical_key for ann in annotations if ann.match == 1]
        evaluator = BlockingEvaluator()
        return [
            evaluator.evaluate(strategy, records_by_source, positives)
            for strategy in strategies
        ]

    @staticmethod
    def _compute_metrics(
        method: str,
        subset: str,
        gold: list[AnnotatedPair],
        pred_map: dict[tuple[str, str], int],
    ) -> MatchingMetrics:
        tp = fp = fn = tn = 0
        for ann in gold:
            pred = pred_map.get(ann.canonical_key, 0)
            if ann.match == 1 and pred == 1:
                tp += 1
            elif ann.match == 0 and pred == 1:
                fp += 1
            elif ann.match == 1 and pred == 0:
                fn += 1
            else:
                tn += 1
        precision = (tp / (tp + fp)) if (tp + fp) > 0 else 0.0
        recall = (tp / (tp + fn)) if (tp + fn) > 0 else 0.0
        f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
        return MatchingMetrics(
            method=method,
            subset=subset,
            tp=tp,
            fp=fp,
            fn=fn,
            tn=tn,
            precision=precision,
            recall=recall,
            f1=f1,
            evaluated_pairs=len(gold),
        )

    def evaluate_matching(
        self,
        decisions_by_method: dict[str, list[MatchDecision]],
        annotations: list[AnnotatedPair],
    ) -> list[MatchingMetrics]:
        if not annotations:
            raise SchemaValidationError(
                "Nessuna coppia annotata trovata: compila la colonna 'match' (0/1) in ann_coppie.csv."
            )
        hard_subset = [ann for ann in annotations if ann.difficile == 1]
        results: list[MatchingMetrics] = []
        for method in sorted(decisions_by_method.keys()):
            pred_map: dict[tuple[str, str], int] = {}
            for dec in decisions_by_method[method]:
                key = dec.canonical_key
                pred_map[key] = max(pred_map.get(key, 0), dec.match)
            results.append(self._compute_metrics(method, "all", annotations, pred_map))
            if hard_subset:
                results.append(self._compute_metrics(method, "difficile", hard_subset, pred_map))
        return results

    @staticmethod
    def summarize_telemetry(telemetry_path: str | Path) -> list[TelemetrySummaryRow]:
        events = TelemetryStore(telemetry_path).read_all()
        buckets: dict[tuple[str, str, str], dict[str, Any]] = {}
        for ev in events:
            key = (
                str(ev.get("model", "")),
                str(ev.get("model_type", "")),
                str(ev.get("strategy", "")),
            )
            acc = buckets.setdefault(
                key,
                {
                    "calls": 0,
                    "cache_hits": 0,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "total_latency_ms": 0.0,
                    "estimated_cost_usd": 0.0,
                },
            )
            acc["calls"] += 1
            acc["cache_hits"] += 1 if ev.get("cache_hit") else 0
            acc["input_tokens"] += int(ev.get("input_tokens") or 0)
            acc["output_tokens"] += int(ev.get("output_tokens") or 0)
            acc["total_latency_ms"] += float(ev.get("latency_ms") or 0.0)
            acc["estimated_cost_usd"] += float(ev.get("estimated_cost_usd") or 0.0)

        rows = [
            TelemetrySummaryRow(
                model=k[0],
                model_type=k[1],
                strategy=k[2],
                **v,
            )
            for k, v in sorted(buckets.items())
        ]
        return rows
