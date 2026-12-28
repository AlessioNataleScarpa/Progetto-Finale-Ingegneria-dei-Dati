"""Sceglie 25 pagine per sito e crea dati/annotazioni/ann_estrazione.csv, da compilare a mano.

Uso: python 1_estrazione/campione_annotazione.py
Non sovrascrive un file già esistente, per non perdere le annotazioni.
"""
import csv
import random

from estrai import WRAPPER
from scarica import DATI, leggi_lista

PAGINE = 25
# Pagine guardate mentre si scriveva il wrapper: valutarlo su queste sarebbe troppo facile.
# Oltre a queste si escludono le prime 25 della lista per sito, usate per la prima prova.
VISTE = {"comingsoon:47397", "comingsoon:1243", "comingsoon:40366", "comingsoon:5710",
         "movieplayer:22765", "movieplayer:299", "movieplayer:131", "movieplayer:8503"}


def main():
    ordine = [r["record_id"] for r in leggi_lista()]
    righe = []
    for sito, campi in WRAPPER.items():
        escluse = VISTE | set([i for i in ordine if i.startswith(sito)][:25])
        with (DATI / "1_estratti" / f"estratti_{sito}.csv").open(encoding="utf-8", newline="") as f:
            film = [r for r in csv.DictReader(f) if r["record_id"] not in escluse]
        for r in random.Random(42).sample(film, PAGINE):
            righe += [[r["record_id"], r["url"], c, r[c], "", "", ""] for c in campi]
    with (DATI / "annotazioni" / "ann_estrazione.csv").open("x", encoding="utf-8", newline="") as f:
        scrittore = csv.writer(f, lineterminator="\n")
        scrittore.writerow(["record_id", "url", "colonna", "valore_estratto",
                            "esito", "valore_corretto", "annotatore"])
        scrittore.writerows(righe)
    print(f"{len(righe)} celle da controllare")


if __name__ == "__main__":
    main()
