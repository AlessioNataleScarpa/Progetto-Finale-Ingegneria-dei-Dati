"""Utility di sviluppo: genera CSV allineati di prova da dati/1_estratti/.

Non modifica MAI dati/2_allineati/ (output ufficiale della Fase 2): scrive
in una directory temporanea/di anteprima isolata per testare la Fase 3 end-to-end.
"""

from __future__ import annotations

import argparse
import csv
import re
from pathlib import Path

from record_linkage.domain.models import SCHEMA_MEDIATO_COLUMNS

_DURATION_RE = re.compile(r"(\d+)")
_YEAR_RE = re.compile(r"(18\d{2}|19\d{2}|20\d{2})")


def _clean_duration(raw: str) -> str:
    match = _DURATION_RE.search(raw or "")
    return match.group(1) if match else ""


def _clean_year(raw: str) -> str:
    match = _YEAR_RE.search(raw or "")
    return match.group(1) if match else ""


def _clean_cast(raw: str, limit: int = 5) -> str:
    items = [p.strip() for p in (raw or "").split("|") if p.strip()]
    return "|".join(items[:limit])


def _clean_money(raw: str) -> str:
    text = (raw or "").strip().lower()
    if not text or "€" in text:
        return ""
    mult = 1
    if "milioni" in text or "milione" in text:
        mult = 1_000_000
    elif "miliardi" in text or "miliardo" in text:
        mult = 1_000_000_000
    num_match = re.search(r"[\d.,]+", text)
    if not num_match:
        return ""
    num_str = num_match.group(0)
    if mult > 1:
        num_str = num_str.replace(".", "").replace(",", ".")
        try:
            return str(int(float(num_str) * mult))
        except ValueError:
            return ""
    digits = re.sub(r"[^\d]", "", num_str)
    return digits


def _map_comingsoon_row(row: dict[str, str]) -> dict[str, str]:
    titolo_it = (row.get("Titolo") or "").strip()
    titolo_orig = (row.get("Titolo originale") or "").strip() or titolo_it
    return {
        "record_id": (row.get("record_id") or "").strip(),
        "url": (row.get("url") or "").strip(),
        "titolo_it": titolo_it,
        "titolo_originale": titolo_orig,
        "titolo_en": "",
        "anno": _clean_year(row.get("Anno", "")),
        "data_uscita_it": "",
        "regia": (row.get("Regia") or "").strip(),
        "cast": _clean_cast(row.get("Attori", "")),
        "generi": (row.get("Genere") or "").strip(),
        "paesi": (row.get("Paese") or "").strip(),
        "durata_min": _clean_duration(row.get("Durata", "")),
        "distribuzione": (row.get("Distribuzione") or "").strip(),
        "sceneggiatura": (row.get("Sceneggiatura") or "").strip(),
        "musiche": (row.get("Musiche") or "").strip(),
        "produzione": (row.get("Produzione") or "").strip(),
        "budget_usd": "",
        "incassi_mondo_usd": "",
    }


def _map_movieplayer_row(row: dict[str, str]) -> dict[str, str]:
    titolo_it = (row.get("Titolo") or "").strip()
    titolo_orig = (row.get("Titolo originale") or "").strip() or titolo_it
    return {
        "record_id": (row.get("record_id") or "").strip(),
        "url": (row.get("url") or "").strip(),
        "titolo_it": titolo_it,
        "titolo_originale": titolo_orig,
        "titolo_en": (row.get("Titolo internazionale") or "").strip(),
        "anno": _clean_year(row.get("Anno", "")),
        "data_uscita_it": "",
        "regia": (row.get("Regia") or "").strip(),
        "cast": _clean_cast(row.get("Cast", "")),
        "generi": (row.get("Genere") or "").strip(),
        "paesi": (row.get("Paese") or "").strip(),
        "durata_min": _clean_duration(row.get("Durata", "")),
        "distribuzione": (row.get("Distribuzione") or "").strip(),
        "sceneggiatura": "",
        "musiche": "",
        "produzione": "",
        "budget_usd": _clean_money(row.get("Budget", "")),
        "incassi_mondo_usd": _clean_money(row.get("Incassi internazionali", "")),
    }


def build_dev_aligned(
    extracted_dir: Path,
    output_dir: Path,
    *,
    limit: int | None = None,
) -> dict[str, int]:
    """Converte estratti_comingsoon.csv e estratti_movieplayer.csv in fixture allineate."""
    output_dir.mkdir(parents=True, exist_ok=True)
    fieldnames = ["record_id", "url", *SCHEMA_MEDIATO_COLUMNS]
    counts: dict[str, int] = {}

    specs = (
        ("comingsoon", extracted_dir / "estratti_comingsoon.csv", _map_comingsoon_row),
        ("movieplayer", extracted_dir / "estratti_movieplayer.csv", _map_movieplayer_row),
    )
    for source, src_path, mapper in specs:
        if not src_path.exists():
            continue
        out_path = output_dir / f"allineati_{source}.csv"
        rows_out: list[dict[str, str]] = []
        with src_path.open("r", encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle):
                mapped = mapper(row)
                if not mapped["record_id"]:
                    continue
                rows_out.append(mapped)
                if limit is not None and len(rows_out) >= limit:
                    break
        with out_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows_out)
        counts[source] = len(rows_out)
    return counts


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    default_in = root / "dati" / "1_estratti"
    default_out = Path(__file__).resolve().parent / ".cache" / "dev_allineati"

    parser = argparse.ArgumentParser(
        description="Genera fixture allineate isolate per sviluppo/test Fase 3."
    )
    parser.add_argument("--input-dir", type=Path, default=default_in)
    parser.add_argument("--output-dir", type=Path, default=default_out)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    counts = build_dev_aligned(args.input_dir, args.output_dir, limit=args.limit)
    print(f"Fixture create in {args.output_dir}: {counts}")


if __name__ == "__main__":
    main()
