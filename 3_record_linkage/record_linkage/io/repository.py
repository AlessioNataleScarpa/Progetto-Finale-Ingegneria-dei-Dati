"""Repository fault-tolerant per i CSV allineati in dati/2_allineati/."""

from __future__ import annotations

import csv
from pathlib import Path

from record_linkage.domain.errors import SchemaValidationError
from record_linkage.domain.models import (
    SCHEMA_MEDIATO_COLUMNS,
    TITLE_COLUMNS,
    EntityRecord,
)


class AlignedCsvRepository:
    """Carica e valida i file `allineati_<sorgente>.csv` secondo PROPOSTA_COLONNE_E_CSV.md."""

    FILE_PREFIX = "allineati_"
    FILE_SUFFIX = ".csv"

    def __init__(self, aligned_dir: str | Path) -> None:
        self.aligned_dir = Path(aligned_dir)

    def discover_files(self) -> dict[str, Path]:
        """Individua tutti i file `allineati_<sorgente>.csv` ordinati per sorgente."""
        if not self.aligned_dir.exists():
            raise SchemaValidationError(
                f"Cartella sorgenti allineate non trovata: {self.aligned_dir}"
            )
        if not self.aligned_dir.is_dir():
            raise SchemaValidationError(
                f"Il percorso indicato non e' una cartella: {self.aligned_dir}"
            )

        found: dict[str, Path] = {}
        for path in sorted(self.aligned_dir.glob(f"{self.FILE_PREFIX}*{self.FILE_SUFFIX}")):
            if not path.is_file():
                continue
            source = path.stem[len(self.FILE_PREFIX) :].strip().lower()
            if not source:
                raise SchemaValidationError(
                    f"Nome file non valido (sorgente vuota): {path.name}"
                )
            found[source] = path

        if not found:
            raise SchemaValidationError(
                f"Nessun file '{self.FILE_PREFIX}*.csv' trovato in {self.aligned_dir}. "
                "Completa la Fase 2 oppure usa dev_bootstrap_allineati.py per testare su dati di prova."
            )
        return found

    def load_source(self, source: str, csv_path: Path) -> list[EntityRecord]:
        """Carica e valida un singolo CSV allineato."""
        try:
            with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
                reader = csv.DictReader(handle)
                if not reader.fieldnames:
                    raise SchemaValidationError(f"File CSV vuoto o privo di header: {csv_path}")

                headers = [h.strip() for h in reader.fieldnames if h is not None]
                if "record_id" not in headers:
                    raise SchemaValidationError(
                        f"Colonna obbligatoria 'record_id' mancante in {csv_path.name}."
                    )
                if not any(col in headers for col in TITLE_COLUMNS):
                    raise SchemaValidationError(
                        f"Almeno una colonna titolo ({', '.join(TITLE_COLUMNS)}) e' obbligatoria in {csv_path.name}."
                    )

                records: list[EntityRecord] = []
                seen_ids: set[str] = set()
                for line_no, row in enumerate(reader, start=2):
                    cleaned_row = {
                        k.strip(): (v if v is not None else "")
                        for k, v in row.items()
                        if k is not None
                    }
                    rid = cleaned_row.get("record_id", "").strip()
                    if not rid:
                        raise SchemaValidationError(
                            f"record_id vuoto in {csv_path.name} alla riga {line_no}."
                        )

                    values = {col: cleaned_row.get(col, "") for col in SCHEMA_MEDIATO_COLUMNS}
                    record = EntityRecord(
                        record_id=rid,
                        values=values,
                        url=cleaned_row.get("url", ""),
                    )

                    if record.source != source.lower():
                        raise SchemaValidationError(
                            f"Sorgente incoerente in {csv_path.name} riga {line_no}: "
                            f"attesa '{source.lower()}', trovata '{record.source}' ({record.record_id})."
                        )
                    if record.record_id in seen_ids:
                        raise SchemaValidationError(
                            f"record_id duplicato in {csv_path.name} riga {line_no}: '{record.record_id}'."
                        )
                    seen_ids.add(record.record_id)
                    records.append(record)

                if not records:
                    raise SchemaValidationError(f"Nessun record presente in {csv_path.name}.")
                return records
        except UnicodeDecodeError as exc:
            raise SchemaValidationError(
                f"Encoding non UTF-8 valido in {csv_path.name}: {exc}"
            ) from exc

    def load_all(self) -> dict[str, list[EntityRecord]]:
        """Carica tutte le sorgenti allineate in un dizionario `{sorgente: [EntityRecord]}`."""
        files = self.discover_files()
        return {source: self.load_source(source, path) for source, path in files.items()}

    def load_all_flat(self) -> list[EntityRecord]:
        """Restituisce una lista piatta di tutti i record ordinati per record_id."""
        grouped = self.load_all()
        flat = [rec for records in grouped.values() for rec in records]
        flat.sort(key=lambda r: r.record_id)
        return flat
