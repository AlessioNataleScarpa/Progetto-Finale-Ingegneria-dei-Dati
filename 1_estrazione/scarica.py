"""Scarica le schede elencate in dati/lista_film.csv e le conserva in dati/html/.

Uso: python 1_estrazione/scarica.py [--limite N]
Si può interrompere e rilanciare: le pagine già scaricate vengono saltate.
"""
import argparse
import csv
import gzip
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser

import requests

DATI = Path(__file__).resolve().parents[1] / "dati"
LISTA = DATI / "lista_film.csv"
USER_AGENT = "ProgettoIngegneriaDeiDati/1.0 (progetto universitario)"
PAUSA = 2.0  # secondi tra due richieste allo stesso sito


class Sito:
    """Richieste a un solo sito: rispetta robots.txt e la pausa tra una e l'altra."""

    def __init__(self, base):
        self.sessione = requests.Session()
        self.sessione.headers["User-Agent"] = USER_AGENT
        self.ultima = 0.0
        # shortcut: robotparser non interpreta i caratteri jolly (/film/*/video/); basta
        # finché scarichiamo solo schede, elenchi per anno e sitemap.
        self.robots = RobotFileParser()
        self.robots.parse(self._get(base + "/robots.txt").text.splitlines())

    def _get(self, url):
        time.sleep(max(0.0, self.ultima + PAUSA - time.monotonic()))
        try:
            return self.sessione.get(url, timeout=30)
        finally:
            self.ultima = time.monotonic()

    def get(self, url):
        if not self.robots.can_fetch(USER_AGENT, url):
            raise PermissionError(f"robots.txt vieta {url}")
        return self._get(url)


def percorso_html(record_id):
    sito, numero = record_id.split(":")
    return DATI / "html" / sito / f"{numero}.html.gz"


def leggi_lista():
    with LISTA.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def scarica_sito(nome, righe):
    da_fare = [r for r in righe if not percorso_html(r["record_id"]).exists()]
    print(f"{nome}: {len(righe) - len(da_fare)} già presenti, {len(da_fare)} da scaricare")
    if not da_fare:
        return
    parti = urlsplit(da_fare[0]["url"])
    sito = Sito(f"{parti.scheme}://{parti.netloc}")
    salvate = 0
    for r in da_fare:
        try:
            risposta = sito.get(r["url"])
        except requests.RequestException as errore:
            print(f"{nome}: saltata {r['url']} ({errore})")
            continue
        if risposta.status_code in (403, 429, 503):
            print(f"{nome}: il sito risponde {risposta.status_code}, mi fermo. Riprova più tardi.")
            break
        if risposta.status_code != 200:
            print(f"{nome}: saltata {r['url']} (HTTP {risposta.status_code})")
            continue
        destinazione = percorso_html(r["record_id"])
        destinazione.parent.mkdir(parents=True, exist_ok=True)
        # Scrittura in due passi: un'interruzione non lascia file a metà.
        provvisorio = destinazione.with_suffix(".tmp")
        provvisorio.write_bytes(gzip.compress(risposta.content))
        os.replace(provvisorio, destinazione)
        salvate += 1
    print(f"{nome}: salvate {salvate} pagine")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limite", type=int, help="massimo di pagine per sito (per le prove)")
    limite = ap.parse_args().limite
    per_sito = {}
    for r in leggi_lista():
        per_sito.setdefault(r["record_id"].split(":")[0], []).append(r)
    with ThreadPoolExecutor() as pool:  # un thread per sito, richieste in fila dentro ogni sito
        list(pool.map(lambda s: scarica_sito(s, per_sito[s][:limite]), per_sito))


if __name__ == "__main__":
    main()
