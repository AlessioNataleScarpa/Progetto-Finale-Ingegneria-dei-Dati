"""Sceglie 120 abbinamenti riga di Wikipedia - film da controllare a mano: 60 accettati e 60 scartati."""
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "comune"))
from dati import DATI, leggi_csv, scrivi_csv

USCITA = DATI / "annotazioni/ann_join.csv"


def main():
    if USCITA.exists():
        sys.exit(f"{USCITA} esiste già: non lo sovrascrivo, contiene annotazioni.")
    caso = random.Random(42)
    scelti = []
    for file, unito in (("join", 1), ("join_scartati", 0)):
        righe = leggi_csv(DATI / f"4_finali/{file}.csv")
        for r in caso.sample(righe, 60):
            scelti.append({c: r[c] for c in ("tabella", "riga", "entity_id", "titolo_wikipedia", "anno_wikipedia",
                                             "titolo_film", "anno_film")}
                          | {"unito": unito, "corretto_proposto": "", "corretto": "", "nota": "", "verificato_da": ""})
    caso.shuffle(scelti)
    scrivi_csv(USCITA, scelti)


if __name__ == "__main__":
    main()
