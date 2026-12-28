"""Confronta i mapping automatici con quello di riferimento (dati/annotazioni/ann_mapping.csv).

Uso: python 2_allineamento/valuta_allineamento.py
"""
from types import SimpleNamespace

from allinea import QUI, compatibile
from dati import DATI, SORGENTI, leggi_csv, scrivi_csv


def misure(trovate, vere):
    giuste = len(trovate & vere)
    p = giuste / len(trovate) if trovate else 0.0
    r = giuste / len(vere) if vere else 0.0
    return p, r, 2 * p * r / (p + r) if giuste else 0.0


def main():
    riferimento = leggi_csv(DATI / "annotazioni" / "ann_mapping.csv")
    righe = leggi_csv(DATI / "2_allineati" / "mapping_metodi.csv")
    schema = {a["nome"]: a for a in leggi_csv(QUI / "schema_mediato.csv")}
    colonne = {(r["sorgente"], r["colonna_sorgente"]): SimpleNamespace(
        tipo=r["tipo"], mediana=float(r["mediana"]) if r["mediana"] else None) for r in righe}
    vere = {(r["sorgente"], r["colonna_sorgente"], r["colonna_comune"])
            for r in riferimento if r["colonna_comune"]}
    if not all(r["verificato_da"] for r in riferimento):
        print("ATTENZIONE: il mapping di riferimento non è ancora stato verificato da una persona.\n")

    uscita = []
    for metodo in list(righe[0])[4:]:
        trovate = {(r["sorgente"], r["colonna_sorgente"], r[metodo]) for r in righe if r[metodo]}
        p, r, f1 = misure(trovate, vere)
        riga = {"metodo": metodo, "precision": f"{p:.3f}", "recall": f"{r:.3f}", "f1": f"{f1:.3f}"}
        for s in SORGENTI:
            parte = misure({t for t in trovate if t[0] == s}, {v for v in vere if v[0] == s})
            riga[f"f1_{s}"] = f"{parte[2]:.3f}"
        # Due colonne della stessa sorgente sullo stesso attributo.
        riga["errori_cardinalita"] = len(trovate) - len({(s, a) for s, _, a in trovate})
        riga["errori_tipo"] = sum(not compatibile(colonne[s, c], schema[a]) for s, c, a in trovate)
        uscita.append(riga)
        print(" ".join(f"{k}={v}" for k, v in riga.items()))
        for s, c, a in sorted(trovate - vere):
            print(f"    di troppo  {s}.{c} -> {a}")
        for s, c, a in sorted(vere - trovate):
            print(f"    mancante   {s}.{c} -> {a}")
    scrivi_csv(DATI / "2_allineati" / "valutazione.csv", uscita)


if __name__ == "__main__":
    main()
