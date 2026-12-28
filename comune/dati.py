"""Percorsi, lettura e scrittura dei CSV, confronto dei testi: usati dalle fasi 2 e 3."""
import csv
import unicodedata
from pathlib import Path

DATI = Path(__file__).resolve().parents[1] / "dati"
SORGENTI = {
    "comingsoon": "sito italiano di cinema ComingSoon",
    "movieplayer": "sito italiano di cinema Movieplayer",
    "kaggle": "dataset internazionale di film in inglese, ricavato da TMDB",
}
csv.field_size_limit(10**8)


def leggi_csv(percorso):
    with percorso.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def scrivi_csv(percorso, righe, modo="w"):
    with percorso.open(modo, encoding="utf-8", newline="") as f:
        scrittore = csv.DictWriter(f, list(righe[0]), lineterminator="\n")
        scrittore.writeheader()
        scrittore.writerows(righe)


def semplifica(testo):
    """Minuscole, senza accenti latini: 'Libertà' e 'liberta' diventano uguali."""
    scomposto = unicodedata.normalize("NFKD", testo.casefold())
    return " ".join("".join(c for c in scomposto if not unicodedata.combining(c)).split())
