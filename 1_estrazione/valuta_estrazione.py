"""Precision e recall del wrapper, per sito e per campo, da dati/annotazioni/ann_estrazione.csv.

Uso: python 1_estrazione/valuta_estrazione.py
Conta solo le righe con l'esito compilato (ok o no) e dice quante ne mancano.
"""
import csv
from collections import defaultdict

from scarica import DATI


def conta(righe):
    """{(sito, colonna): [corretti, estratti, presenti nella pagina]}"""
    conti = defaultdict(lambda: [0, 0, 0])
    for r in righe:
        esito = r["esito"].strip().lower()
        if esito not in ("ok", "no"):
            raise ValueError(f"esito non valido: {r['esito']!r} in {r['record_id']}, {r['colonna']}")
        estratto = bool(r["valore_estratto"])
        # Con "ok" la pagina ha il campo se il wrapper l'ha letto; con "no" se c'è un valore corretto.
        presente = estratto if esito == "ok" else bool(r["valore_corretto"].strip())
        for chiave in ((r["record_id"].split(":")[0], r["colonna"]), (r["record_id"].split(":")[0], "TOTALE")):
            conti[chiave][0] += estratto and esito == "ok"
            conti[chiave][1] += estratto
            conti[chiave][2] += presente
    return conti


def main():
    with (DATI / "annotazioni" / "ann_estrazione.csv").open(encoding="utf-8-sig", newline="") as f:
        righe = list(csv.DictReader(f))
    fatte = [r for r in righe if r["esito"].strip()]
    print(f"{len(fatte)} celle annotate su {len(righe)}")
    if not fatte:
        return
    with (DATI / "1_estratti" / "valutazione.csv").open("w", encoding="utf-8", newline="") as f:
        scrittore = csv.writer(f, lineterminator="\n")
        scrittore.writerow(["sito", "colonna", "corretti", "estratti", "presenti", "precision", "recall"])
        for (sito, colonna), (corretti, estratti, presenti) in conta(fatte).items():
            p = f"{corretti / estratti:.3f}" if estratti else ""
            r = f"{corretti / presenti:.3f}" if presenti else ""
            scrittore.writerow([sito, colonna, corretti, estratti, presenti, p, r])
            print(f"{sito:12} {colonna:24} precision {p or '-':6} recall {r or '-':6} ({presenti} nella pagina)")


if __name__ == "__main__":
    main()
