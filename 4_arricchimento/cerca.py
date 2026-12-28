"""Cerca nel dump di Wikipedia le tabelle che condividono più valori con le colonne della tabella integrata.

Avvia da solo il motore dell'HW5. Scrive dati/4_finali/ricerca.csv e ricerca_tempi.csv.
"""
import subprocess
import sys
import time
from pathlib import Path

import requests

sys.path.append(str(Path(__file__).resolve().parents[1] / "comune"))
from dati import DATI, SORGENTI, leggi_csv, scrivi_csv

MOTORE = Path(__file__).parent / "jts/target/jts.jar"
INDICE = DATI / "esterni/indice_wikipedia"
PORTA = 8099
URL = f"http://127.0.0.1:{PORTA}/api"
K = 10


def in_piu_sorgenti(film):
    return sum(bool(film[f"record_id__{s}"]) for s in SORGENTI) >= 2


# nome della query: (colonna, quali film)
QUERY = {
    "titolo_inglese": ("titolo_en__kaggle", in_piu_sorgenti),
    "titolo_animazione": ("titolo_en__kaggle", lambda f: in_piu_sorgenti(f) and "Animazione" in f["generi__kaggle"]),
    "titolo_italiano": ("titolo_it__comingsoon", in_piu_sorgenti),
    "originale_italiani": ("titolo_originale__kaggle", lambda f: f["paesi__kaggle"].split("|")[0] == "IT"),
    "regia": ("regia__kaggle", in_piu_sorgenti),
    "musiche": ("musiche__kaggle", in_piu_sorgenti),
    "anno": ("anno__kaggle", in_piu_sorgenti),
}


def valori(film, colonna, scegli):
    return sorted({v for f in film if scegli(f) for v in f[colonna].split("|") if v})


def prime_tabelle(risultati, k=K):
    """Il motore ordina colonne: di ogni tabella resta solo la colonna migliore."""
    viste = {}
    for r in risultati:
        viste.setdefault(r["tableId"], r)
    return list(viste.values())[:k]


def interroga(elenco, algoritmo):
    corpo = {"values": elenco, "k": 5 * K, "algorithm": algoritmo, "tieBreaker": "size",
             "sameType": True, "normalizer": "enhanced"}
    risposta = requests.post(f"{URL}/search", json=corpo, timeout=60)
    risposta.raise_for_status()
    return risposta.json()


def aspetta(motore):
    for _ in range(60):
        if motore.poll() is not None:
            sys.exit("Il motore non parte: controllare jar, indice e porta.")
        try:
            return requests.get(f"{URL}/info", timeout=2).raise_for_status()
        except requests.RequestException:
            time.sleep(0.5)
    sys.exit("Il motore non risponde.")


def main():
    film = leggi_csv(DATI / "3_integrati/integrata.csv")
    motore = subprocess.Popen(["java", "-Xmx2g", "-jar", str(MOTORE), "serve", "--index", str(INDICE),
                               "--port", str(PORTA), "--normalizer", "enhanced"], stdout=subprocess.DEVNULL)
    trovate, tempi = [], []
    try:
        aspetta(motore)
        for nome, (colonna, scegli) in QUERY.items():
            elenco = valori(film, colonna, scegli)
            classifiche = {}
            for algoritmo in ("mergelist", "mergeopt"):
                interroga(elenco, algoritmo)  # a vuoto, per non misurare il caricamento dal disco
                r = interroga(elenco, algoritmo)
                classifiche[algoritmo] = [(h["columnId"], h["overlap"]) for h in r["hits"]]
                tempi.append({"query": nome, "algoritmo": algoritmo, "valori": r["stats"]["querySize"],
                              "valori_nel_dump": r["stats"]["tokensFound"], "postings_letti": r["stats"]["postingsRead"],
                              "millisecondi": round(r["stats"]["elapsedMillis"], 1)})
            assert classifiche["mergelist"] == classifiche["mergeopt"], nome
            for posto, h in enumerate(prime_tabelle(r["hits"]), 1):
                trovate.append({"query": nome, "colonna_query": colonna, "posto": posto, "tabella": h["tableId"],
                                "colonna": h["columnIndex"], "intestazione": h["header"], "in_comune": h["overlap"],
                                "valori_colonna": h["columnSize"]})
            print(f"{nome}: {len(elenco)} valori, prima tabella {trovate[-K]['tabella'].split('/')[-1][:60]}")
    finally:
        motore.terminate()
    scrivi_csv(DATI / "4_finali/ricerca.csv", trovate)
    scrivi_csv(DATI / "4_finali/ricerca_tempi.csv", tempi)


if __name__ == "__main__":
    main()
