"""I film delle tre sorgenti, pronti per essere confrontati."""
import re
import sys
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

from rapidfuzz import fuzz

sys.path.append(str(Path(__file__).resolve().parents[1] / "comune"))
from dati import DATI, SORGENTI, leggi_csv, semplifica  # noqa: E402

TITOLI = ("titolo_it", "titolo_originale", "titolo_en")
COPPIE_DI_SORGENTI = list(combinations(SORGENTI, 2))
MOTIVI = ("titolo", "regia", "cast", "scarto_anno", "scarto_durata")


@dataclass(frozen=True)
class Film:
    id: str
    riga: dict
    titoli: frozenset
    regia: frozenset
    cast: frozenset
    anno: int
    durata: int | None

    def __hash__(self):
        return hash(self.id)


def parole(testo):
    return " ".join(re.sub(r"[\W_]+", " ", semplifica(testo)).split())


def crea(riga):
    def persone(colonna):
        return frozenset(p for v in riga[colonna].split("|") if (p := parole(v)))

    titoli = {re.sub(r"\((film tv|miniserie tv[^)]*)\)", "", riga[c], flags=re.IGNORECASE) for c in TITOLI}
    return Film(riga["record_id"], riga, frozenset(t for x in titoli if (t := parole(x))),
                persone("regia"), persone("cast"), int(riga["anno"]),
                int(riga["durata_min"]) if riga["durata_min"] else None)


def carica():
    return {s: [crea(r) for r in leggi_csv(DATI / "2_allineati" / f"allineati_{s}.csv")] for s in SORGENTI}


def persone_comuni(a, b):
    """Quota di persone in comune sulla lista più corta. None se una delle due è vuota."""
    if not a or not b:
        return None
    corta, lunga = sorted((a, b), key=len)
    return sum(any(fuzz.ratio(x, y) >= 85 for y in lunga) for x in corta) / len(corta)


def confronta(a, b):
    """Quanto si somigliano due film, campo per campo. None = dato mancante."""
    durate = a.durata is not None and b.durata is not None
    return {
        "titolo": max(fuzz.token_sort_ratio(x, y) for x in a.titoli for y in b.titoli) / 100,
        "regia": persone_comuni(a.regia, b.regia),
        "cast": persone_comuni(a.cast, b.cast),
        "scarto_anno": abs(a.anno - b.anno),
        "scarto_durata": abs(a.durata - b.durata) if durate else None,
    }
