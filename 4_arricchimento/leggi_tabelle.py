"""Estrae dal dump di Wikipedia il contenuto delle tabelle trovate da cerca.py.

Scrive dati/4_finali/tabelle_wikipedia.jsonl: ogni cella è [testo, pagina collegata].
"""
import gzip
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "comune"))
from dati import DATI, leggi_csv

DUMP = DATI / "esterni/tables.tar.gz"


def griglia(tabella):
    """Righe di intestazione e righe di dati, come fa il motore: intestazione = tutte le celle sono header."""
    righe = {}
    for c in tabella["cells"]:
        righe.setdefault(c["Coordinates"]["row"], {})[c["Coordinates"]["column"]] = c
    larghezza = 1 + max(col for r in righe.values() for col in r)
    testa, dati = [[] for _ in range(larghezza)], []
    for _, riga in sorted(righe.items()):
        if all(c.get("isHeader") for c in riga.values()):
            for col, c in riga.items():
                testo = c.get("cleanedText", "").strip()
                if testo and testo not in testa[col]:
                    testa[col].append(testo)
        else:
            celle = [riga.get(col, {}) for col in range(larghezza)]
            dati.append([[c.get("cleanedText", "").strip(), next((l.get("Href", "") for l in c.get("Rows") or []), "")]
                         for c in celle])
    return [" / ".join(t) for t in testa], dati


def main():
    mancano = {r["tabella"] for r in leggi_csv(DATI / "4_finali/ricerca.csv")}
    totale, trovate = len(mancano), []
    with gzip.open(DUMP, "rb") as dump:
        for riga in dump:
            # l'id è all'inizio della riga: si legge il JSON intero solo per le tabelle cercate
            inizio = riga.find(b'"id":"', 0, 400)
            if inizio < 0:
                continue
            identificativo = json.loads(riga[inizio + 5:riga.index(b'"', inizio + 6) + 1])
            if identificativo in mancano:
                tabella = json.loads(riga[riga.index(b'{"_id"'):])
                testa, dati = griglia(tabella)
                trovate.append({"id": identificativo, "intestazioni": testa, "righe": dati})
                mancano.remove(identificativo)
                if not mancano:
                    break
    trovate.sort(key=lambda t: t["id"])
    with open(DATI / "4_finali/tabelle_wikipedia.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for t in trovate:
            f.write(json.dumps(t, ensure_ascii=False) + "\n")
    print(f"{len(trovate)} tabelle su {totale}; non trovate: {sorted(mancano)}")


if __name__ == "__main__":
    main()
