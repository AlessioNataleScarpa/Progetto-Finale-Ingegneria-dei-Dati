"""Scrittura atomica dei CSV ufficiali di output in dati/3_integrati/."""

from __future__ import annotations

import csv
import os
from pathlib import Path

from record_linkage.clustering.resolver import ClusteringConflict
from record_linkage.domain.models import (
    SCHEMA_MEDIATO_COLUMNS,
    EntityCluster,
    MatchDecision,
)


def _atomic_write_csv(
    path: Path, fieldnames: list[str], rows: list[dict[str, str]]
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    try:
        with tmp_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise
    return path


class LinkageOutputWriter:
    """Genera coppie.csv, entita.csv, integrata.csv (ZERO data fusion) e conflitti."""

    DEFAULT_SOURCE_ORDER: tuple[str, ...] = ("kaggle", "comingsoon", "movieplayer")

    def __init__(self, output_dir: str | Path) -> None:
        self.output_dir = Path(output_dir)

    def _ordered_sources(self, clusters: list[EntityCluster]) -> list[str]:
        present = {rec.source for c in clusters for rec in c.records}
        ordered = [s for s in self.DEFAULT_SOURCE_ORDER if s in present]
        extras = sorted(present - set(ordered))
        return ordered + extras

    def write_pairs(self, decisions: list[MatchDecision], filename: str = "coppie.csv") -> Path:
        fieldnames = ["record_id_a", "record_id_b", "blocking", "metodo", "punteggio", "match"]
        ordered = sorted(
            decisions,
            key=lambda d: (d.metodo, d.blocking, d.record_id_a, d.record_id_b),
        )
        rows = [d.to_csv_row() for d in ordered]
        return _atomic_write_csv(self.output_dir / filename, fieldnames, rows)

    def write_entities(self, clusters: list[EntityCluster], filename: str = "entita.csv") -> Path:
        fieldnames = ["entity_id", "record_id"]
        rows: list[dict[str, str]] = []
        for cluster in clusters:
            for rec in cluster.records:
                rows.append({"entity_id": cluster.entity_id, "record_id": rec.record_id})
        return _atomic_write_csv(self.output_dir / filename, fieldnames, rows)

    def write_integrated(
        self,
        clusters: list[EntityCluster],
        filename: str = "integrata.csv",
    ) -> Path:
        """Tabella unica wide: una colonna per sorgente (`<col>__<sorgente>`), zero data fusion."""
        sources = self._ordered_sources(clusters)
        fieldnames = ["entity_id"]
        for src in sources:
            fieldnames.append(f"record_id__{src}")
        for col in SCHEMA_MEDIATO_COLUMNS:
            for src in sources:
                fieldnames.append(f"{col}__{src}")

        rows: list[dict[str, str]] = []
        for cluster in clusters:
            by_src = cluster.record_by_source()
            row: dict[str, str] = {"entity_id": cluster.entity_id}
            for src in sources:
                recs = by_src.get(src, [])
                row[f"record_id__{src}"] = "|".join(r.record_id for r in recs)
            for col in SCHEMA_MEDIATO_COLUMNS:
                for src in sources:
                    recs = by_src.get(src, [])
                    if not recs:
                        row[f"{col}__{src}"] = ""
                    elif len(recs) == 1:
                        row[f"{col}__{src}"] = recs[0].get(col)
                    else:
                        # In modalita' rilassata preserva tutti i valori non vuoti senza fonderli
                        vals = [r.get(col) for r in recs if r.get(col)]
                        row[f"{col}__{src}"] = " || ".join(vals)
            rows.append(row)
        return _atomic_write_csv(self.output_dir / filename, fieldnames, rows)

    def write_conflicts(
        self,
        conflicts: list[ClusteringConflict],
        filename: str = "conflitti_clustering.csv",
    ) -> Path:
        fieldnames = [
            "record_id_a",
            "record_id_b",
            "punteggio",
            "sorgenti_in_conflitto",
            "motivo",
        ]
        rows = [c.to_csv_row() for c in conflicts]
        return _atomic_write_csv(self.output_dir / filename, fieldnames, rows)

    def write_all(
        self,
        decisions: list[MatchDecision],
        clusters: list[EntityCluster],
        conflicts: list[ClusteringConflict],
    ) -> dict[str, Path]:
        paths = {
            "coppie": self.write_pairs(decisions),
            "entita": self.write_entities(clusters),
            "integrata": self.write_integrated(clusters),
        }
        if conflicts:
            paths["conflitti"] = self.write_conflicts(conflicts)
        return paths
