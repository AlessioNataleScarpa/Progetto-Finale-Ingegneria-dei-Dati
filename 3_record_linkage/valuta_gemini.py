"""Valuta le scelte di gemini-decision-2 (ComEM di record_linkage/) sulle coppie annotate.

Uso: python 3_record_linkage/valuta_gemini.py
Legge le risposte già salvate in dati/llm/gemini_linkage.jsonl: non servono rete né chiave.
"""
import json

from valuta_linkage import carica_annotazioni, misure  # per primo: imposta il percorso di comune/
from dati import DATI, scrivi_csv

MODI = {"separate 1-1": "una sorgente alla volta, un solo film",
        "insieme 1-1": "sorgenti insieme, un solo film",
        "insieme 1-N": "sorgenti insieme, più film"}


def main():
    annotate = carica_annotazioni()
    vere = {c for c, (m, _) in annotate.items() if m}
    previste = {modo: set() for modo in MODI}
    with (DATI / "llm" / "gemini_linkage.jsonl").open(encoding="utf-8") as f:
        for r in map(json.loads, f):
            previste[r["modo"]] |= {(r["scheda"], c) for c, (scelto, _) in r["candidati"].items() if scelto}
    righe = []
    for modo, nome in MODI.items():
        for gruppo, coppie in {"tutte": list(annotate), "difficili": [c for c in annotate if annotate[c][1]]}.items():
            righe.append({"modo": nome, "coppie": gruppo, "quante": len(coppie), **misure(previste[modo], vere, coppie)})
            print(" ", righe[-1])
        print("     mancanti:", sorted(vere - previste[modo])[:3], "di troppo:", sorted(previste[modo] & set(annotate) - vere)[:3])
    scrivi_csv(DATI / "3_integrati" / "valutazione_gemini.csv", righe)


if __name__ == "__main__":
    main()
