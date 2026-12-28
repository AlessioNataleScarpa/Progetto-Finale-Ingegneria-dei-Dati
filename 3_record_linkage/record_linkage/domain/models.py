"""Entita' e Value Object del dominio Record Linkage (Information Expert).

Questo modulo non importa alcun altro package del progetto (ADP).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

from .errors import SchemaValidationError

# Exact 16 mediated columns from docs/PROPOSTA_COLONNE_E_CSV.md
SCHEMA_MEDIATO_COLUMNS: tuple[str, ...] = (
    "titolo_it",
    "titolo_originale",
    "titolo_en",
    "anno",
    "data_uscita_it",
    "regia",
    "cast",
    "generi",
    "paesi",
    "durata_min",
    "distribuzione",
    "sceneggiatura",
    "musiche",
    "produzione",
    "budget_usd",
    "incassi_mondo_usd",
)

TITLE_COLUMNS: tuple[str, ...] = ("titolo_it", "titolo_originale", "titolo_en")

LIST_COLUMNS: frozenset[str] = frozenset(
    {
        "regia",
        "cast",
        "generi",
        "paesi",
        "sceneggiatura",
        "musiche",
        "produzione",
    }
)

_NON_ALNUM_RE = re.compile(r"[^a-z0-9\s]+")
_MULTISPACE_RE = re.compile(r"\s+")
_YEAR_RE = re.compile(r"\b(18\d{2}|19\d{2}|20\d{2})\b")
_INT_RE = re.compile(r"\d+")
_NULL_MARKERS = frozenset({"", "n/d", "nd", "null", "none", "nan", "-"})


def normalize_text(value: str) -> str:
    """Normalizza una stringa per confronti lessicali (NFKD, lowercase, solo alnum)."""
    if not value:
        return ""
    decomposed = unicodedata.normalize("NFKD", value)
    ascii_only = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    lowered = ascii_only.lower()
    cleaned = _NON_ALNUM_RE.sub(" ", lowered)
    return _MULTISPACE_RE.sub(" ", cleaned).strip()


def clean_cell(value: Any) -> str:
    """Converte una cella CSV in stringa pulita rispettando le convenzioni vuote."""
    if value is None:
        return ""
    text = str(value).strip()
    if text.lower() in _NULL_MARKERS:
        return ""
    return text


@dataclass(frozen=True)
class EntityRecord:
    """Rappresenta un singolo record film proveniente da una sorgente allineata."""

    record_id: str
    values: dict[str, str] = field(default_factory=dict)
    url: str = ""

    def __post_init__(self) -> None:
        rid = (self.record_id or "").strip()
        if ":" not in rid:
            raise SchemaValidationError(
                f"record_id non valido '{self.record_id}': atteso formato 'sorgente:id'."
            )
        src, local_id = rid.split(":", 1)
        if not src.strip() or not local_id.strip():
            raise SchemaValidationError(
                f"record_id non valido '{self.record_id}': sorgente e id devono essere non vuoti."
            )
        normalized_values = {
            col: clean_cell(self.values.get(col, "")) for col in SCHEMA_MEDIATO_COLUMNS
        }
        object.__setattr__(self, "record_id", f"{src.strip().lower()}:{local_id.strip()}")
        object.__setattr__(self, "values", normalized_values)
        object.__setattr__(self, "url", clean_cell(self.url))

    @property
    def source(self) -> str:
        return self.record_id.split(":", 1)[0]

    @property
    def local_id(self) -> str:
        return self.record_id.split(":", 1)[1]

    def get(self, column: str) -> str:
        return self.values.get(column, "")

    def all_titles(self, *, normalized: bool = False) -> list[str]:
        """Restituisce tutti i titoli non vuoti deduplicati preservando l'ordine."""
        seen: set[str] = set()
        result: list[str] = []
        for col in TITLE_COLUMNS:
            raw = self.values.get(col, "")
            if not raw:
                continue
            item = normalize_text(raw) if normalized else raw
            if not item:
                continue
            key = normalize_text(raw)
            if key not in seen:
                seen.add(key)
                result.append(item)
        return result

    def primary_title(self) -> str:
        """Restituisce il titolo piu' rappresentativo per visualizzazione e log."""
        titles = self.all_titles(normalized=False)
        return titles[0] if titles else self.record_id

    def list_values(self, column: str, *, normalized: bool = False) -> list[str]:
        """Restituisce i token di una colonna lista separata da '|'."""
        raw = self.values.get(column, "")
        if not raw:
            return []
        items = [part.strip() for part in raw.split("|") if part.strip()]
        if normalized:
            return [normalize_text(item) for item in items if normalize_text(item)]
        return items

    def year_int(self) -> int | None:
        """Estrae l'anno intero a 4 cifre se presente."""
        raw = self.values.get("anno", "")
        if not raw:
            return None
        match = _YEAR_RE.search(raw)
        return int(match.group(1)) if match else None

    def duration_int(self) -> int | None:
        """Estrae la durata in minuti come intero positivo se presente."""
        raw = self.values.get("durata_min", "")
        if not raw:
            return None
        match = _INT_RE.search(raw)
        if not match:
            return None
        minutes = int(match.group(0))
        return minutes if minutes > 0 else None

    def director_names(self, *, normalized: bool = True) -> list[str]:
        return self.list_values("regia", normalized=normalized)

    def cast_names(self, *, normalized: bool = True, limit: int = 5) -> list[str]:
        return self.list_values("cast", normalized=normalized)[:limit]

    def blocking_text(self) -> str:
        """Testo composito normalizzato per blocking token/trigrammi cross-linguale."""
        parts: list[str] = []
        parts.extend(self.all_titles(normalized=True))
        parts.extend(self.director_names(normalized=True))
        year = self.year_int()
        if year is not None:
            parts.append(str(year))
        return " ".join(p for p in parts if p)

    def to_comem_text(self, *, max_cast: int = 5) -> str:
        """Serializzazione compatta e deterministica dei soli attributi non vuoti."""
        fields: list[str] = []
        label_map: tuple[tuple[str, str], ...] = (
            ("titolo_it", "Title IT"),
            ("titolo_originale", "Original Title"),
            ("titolo_en", "Title EN"),
            ("anno", "Year"),
            ("regia", "Director"),
            ("cast", "Cast"),
            ("generi", "Genres"),
            ("paesi", "Countries"),
            ("durata_min", "Runtime (min)"),
            ("distribuzione", "Distributor"),
            ("produzione", "Production"),
        )
        for col, label in label_map:
            val = self.values.get(col, "")
            if not val:
                continue
            if col == "cast":
                val = ", ".join(self.list_values("cast")[:max_cast])
            elif col in LIST_COLUMNS:
                val = ", ".join(self.list_values(col))
            fields.append(f"{label}: {val}")
        if not fields:
            return f"ID: {self.record_id}"
        return " | ".join(fields)


@dataclass(frozen=True)
class CandidatePair:
    """Coppia di record candidati prodotta da una strategia di blocking."""

    record_a: EntityRecord
    record_b: EntityRecord
    blocking: str
    blocking_score: float = 0.0
    allow_same_source: bool = False

    def __post_init__(self) -> None:
        if self.record_a.record_id == self.record_b.record_id:
            raise SchemaValidationError(
                f"Coppia candidata riflessiva non ammessa: '{self.record_a.record_id}'."
            )
        if not self.allow_same_source and self.record_a.source == self.record_b.source:
            raise SchemaValidationError(
                f"Coppia intra-sorgente non ammessa ({self.record_a.record_id}, {self.record_b.record_id})."
            )

    @property
    def canonical_key(self) -> tuple[str, str]:
        """Chiave ordinata indipendente dall'ordine (A, B) vs (B, A)."""
        a_id, b_id = self.record_a.record_id, self.record_b.record_id
        return (a_id, b_id) if a_id < b_id else (b_id, a_id)

    @property
    def record_id_a(self) -> str:
        return self.record_a.record_id

    @property
    def record_id_b(self) -> str:
        return self.record_b.record_id


@dataclass(frozen=True)
class CandidateList:
    """Formulazione ComEM: un record anchor e i suoi candidati potenziali ordinati."""

    anchor: EntityRecord
    candidates: tuple[EntityRecord, ...]
    blocking: str
    scores: tuple[float, ...] = ()

    def __post_init__(self) -> None:
        if self.scores and len(self.scores) != len(self.candidates):
            raise SchemaValidationError(
                "CandidateList: la lunghezza di scores deve coincidere con quella di candidates."
            )

    def top_k(self, k: int) -> CandidateList:
        """Restituisce una nuova CandidateList limitata ai primi k candidati."""
        if k <= 0:
            return CandidateList(
                anchor=self.anchor,
                candidates=(),
                blocking=self.blocking,
                scores=(),
            )
        return CandidateList(
            anchor=self.anchor,
            candidates=self.candidates[:k],
            blocking=self.blocking,
            scores=self.scores[:k] if self.scores else (),
        )


@dataclass(frozen=True)
class MatchDecision:
    """Decisione di matching su una coppia di record (contratto coppie.csv)."""

    record_id_a: str
    record_id_b: str
    blocking: str
    metodo: str
    punteggio: float
    match: int
    details: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not (0.0 <= float(self.punteggio) <= 1.0):
            raise SchemaValidationError(
                f"punteggio fuori intervallo [0, 1]: {self.punteggio}"
            )
        if self.match not in (0, 1):
            raise SchemaValidationError(
                f"match non valido ({self.match}): atteso 0 oppure 1."
            )
        object.__setattr__(self, "punteggio", round(float(self.punteggio), 6))

    @property
    def canonical_key(self) -> tuple[str, str]:
        return (
            (self.record_id_a, self.record_id_b)
            if self.record_id_a < self.record_id_b
            else (self.record_id_b, self.record_id_a)
        )

    def to_csv_row(self) -> dict[str, str]:
        return {
            "record_id_a": self.record_id_a,
            "record_id_b": self.record_id_b,
            "blocking": self.blocking,
            "metodo": self.metodo,
            "punteggio": f"{self.punteggio:.4f}",
            "match": str(self.match),
        }


@dataclass(frozen=True)
class EntityCluster:
    """Entita' risolta che raggruppa record riferiti allo stesso film."""

    entity_id: str
    records: tuple[EntityRecord, ...]

    def __post_init__(self) -> None:
        if not self.entity_id.strip():
            raise SchemaValidationError("entity_id non puo' essere vuoto.")
        if not self.records:
            raise SchemaValidationError(
                f"EntityCluster '{self.entity_id}' non puo' essere vuoto."
            )

    def sources(self) -> list[str]:
        return sorted({rec.source for rec in self.records})

    def has_source_conflict(self) -> bool:
        """Restituisce True se il cluster contiene piu' di un record dalla stessa sorgente."""
        seen: set[str] = set()
        for rec in self.records:
            if rec.source in seen:
                return True
            seen.add(rec.source)
        return False

    def record_by_source(self) -> dict[str, list[EntityRecord]]:
        grouped: dict[str, list[EntityRecord]] = {}
        for rec in self.records:
            grouped.setdefault(rec.source, []).append(rec)
        return grouped


@dataclass(frozen=True)
class BlockingMetrics:
    """Metriche di valutazione di una strategia di blocking."""

    strategy: str
    candidate_pairs: int
    total_possible_pairs: int
    true_positives_found: int
    total_true_positives: int
    pair_completeness: float
    reduction_ratio: float
    elapsed_ms: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "strategy": self.strategy,
            "candidate_pairs": self.candidate_pairs,
            "total_possible_pairs": self.total_possible_pairs,
            "true_positives_found": self.true_positives_found,
            "total_true_positives": self.total_true_positives,
            "pair_completeness": round(self.pair_completeness, 4),
            "reduction_ratio": round(self.reduction_ratio, 6),
            "elapsed_ms": round(self.elapsed_ms, 2),
        }


@dataclass(frozen=True)
class MatchingMetrics:
    """Metriche di valutazione di un metodo di matching."""

    method: str
    subset: str
    tp: int
    fp: int
    fn: int
    tn: int
    precision: float
    recall: float
    f1: float
    evaluated_pairs: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "method": self.method,
            "subset": self.subset,
            "evaluated_pairs": self.evaluated_pairs,
            "tp": self.tp,
            "fp": self.fp,
            "fn": self.fn,
            "tn": self.tn,
            "precision": round(self.precision, 4),
            "recall": round(self.recall, 4),
            "f1": round(self.f1, 4),
        }
