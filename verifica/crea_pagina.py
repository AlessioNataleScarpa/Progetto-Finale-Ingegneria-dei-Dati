"""Crea verifica/verifica.html: la pagina per controllare a mano le etichette di dati/annotazioni.

Uso: python 1_estrazione/leggi_kaggle.py  (serve estratti_kaggle.csv, per gli esempi del mapping)
     python verifica/crea_pagina.py
La pagina è un file solo e funziona senza rete, a parte i link alle schede dei film.
"""
import json
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path += [str(QUI.parent / "comune"), str(QUI.parent / "2_allineamento"), str(QUI.parent / "4_arricchimento")]
from allinea import carica_colonne  # noqa: E402
from dati import DATI, SORGENTI, leggi_csv  # noqa: E402
from valuta_arricchimento import CONTENUTO  # noqa: E402

NOMI = ["Alessio Pecilli", "Alessio Natale Scarpa", "Matteo Cerretani"]
SCHEDA = ["titolo_it", "titolo_originale", "titolo_en", "anno", "regia", "cast", "durata_min", "paesi", "generi"]


def annotazioni(nome):
    return leggi_csv(DATI / "annotazioni" / f"ann_{nome}.csv")


def estrazione():
    pagine = {}
    for r in annotazioni("estrazione"):
        p = pagine.setdefault(r["record_id"], {"id": r["record_id"], "url": r["url"], "campi": [], "proposta": {}})
        p["campi"].append([r["colonna"], r["valore_estratto"]])
        if r["esito"] == "no":
            p["proposta"][r["colonna"]] = r["valore_corretto"]
    return list(pagine.values())


def mapping():
    esempi = {(c.sorgente, c.nome): c.campione[:5] for c in carica_colonne()}
    return [{"id": f"{r['sorgente']}|{r['colonna_sorgente']}", "sorgente": r["sorgente"], "colonna": r["colonna_sorgente"],
             "esempi": esempi[r["sorgente"], r["colonna_sorgente"]], "proposta": r["colonna_comune"], "motivo": r["nota"],
             "chi": list(SORGENTI).index(r["sorgente"])} for r in annotazioni("mapping")]


def coppie():
    righe = sorted(annotazioni("coppie"), key=lambda r: r["difficile"] != "1")
    servono = {r[k] for r in righe for k in ("record_id_a", "record_id_b")}
    film = {r["record_id"]: r for s in SORGENTI for r in leggi_csv(DATI / "2_allineati" / f"allineati_{s}.csv")
            if r["record_id"] in servono}

    def scheda(chiave, url):
        r = film[chiave]
        valori = {c: r[c].replace("|", ", ") for c in SCHEDA}
        valori["cast"] = ", ".join(r["cast"].split("|")[:6])
        return {"sorgente": chiave.split(":")[0], "url": url} | valori
    return [{"id": f"{r['record_id_a']}|{r['record_id_b']}", "difficile": r["difficile"] == "1",
             "a": scheda(r["record_id_a"], r["url_a"]), "b": scheda(r["record_id_b"], r["url_b"]),
             "proposta": int(r["match_proposto"]), "motivo": r["nota"]} for r in righe]


def tabelle():
    return [{"id": f"{r['query']}|{r['posto']}", "cerca": CONTENUTO[r["query"]], "colonna": r["colonna"],
             "pagina": r["url"].split("/")[-1].replace("_", " "), "url": r["url"], "altre": r["altre_colonne"].split(" ; "),
             "righe": [x.split(" ; ") for x in r["righe_di_esempio"].split(" // ")],
             "proposta": int(r["sensato_proposto"]), "motivo": r["motivo"]} for r in annotazioni("tabelle")]


def join():
    with (DATI / "4_finali" / "tabelle_wikipedia.jsonl").open(encoding="utf-8") as f:
        wiki = {t["id"]: t for t in map(json.loads, f)}
    finale = {r["entity_id"]: r for r in leggi_csv(DATI / "3_integrati" / "integrata.csv")}

    def tutti(r, colonna):
        return " / ".join(dict.fromkeys(r[c].replace("|", ", ") for c in r if c.startswith(colonna + "__") and r[c]))
    casi = []
    for r in annotazioni("join"):
        t, film = wiki[r["tabella"]], finale[r["entity_id"]]
        casi.append({"id": f"{r['tabella']}|{r['riga']}|{r['entity_id']}",
                     "pagina": r["tabella"].split("/")[-1].split("?")[0].replace("_", " "),
                     "url": "https://en.wikipedia.org/wiki/" + r["tabella"].split("/")[-1].split("?")[0],
                     "riga": [[h, c[0]] for h, c in zip(t["intestazioni"], t["righe"][int(r["riga"])])],
                     "film": {"titolo": r["titolo_film"], "anno": r["anno_film"], "regia": tutti(film, "regia"),
                              "durata_min": tutti(film, "durata_min"), "paesi": tutti(film, "paesi")},
                     "proposta": int(r["corretto_proposto"]), "motivo": r["nota"]})
    return casi


def main():
    casi = {"estrazione": estrazione(), "mapping": mapping(), "coppie": coppie(), "tabelle": tabelle(), "join": join()}
    for lista in casi.values():
        for i, c in enumerate(lista):
            c.setdefault("chi", i % len(NOMI))  # un terzo di ogni fase a testa: ognuno le vede tutte
    schema = {r["nome"]: r["descrizione"] for r in leggi_csv(QUI.parent / "2_allineamento" / "schema_mediato.csv")}
    dati = json.dumps({"nomi": NOMI, "schema": schema, "casi": casi}, ensure_ascii=False, separators=(",", ":"))
    modello = (QUI / "modello.html").read_text(encoding="utf-8")
    pagina = modello.replace("/*DATI*/null", dati.replace("<", "\\u003c"))
    (QUI / "verifica.html").write_text(pagina, encoding="utf-8", newline="\n")
    print({k: len(v) for k, v in casi.items()}, {n: sum(c["chi"] == i for v in casi.values() for c in v) for i, n in enumerate(NOMI)})


if __name__ == "__main__":
    main()
