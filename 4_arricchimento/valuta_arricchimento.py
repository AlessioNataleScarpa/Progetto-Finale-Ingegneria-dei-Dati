"""Valuta la ricerca (precision nelle prime 10), il join (precision e recall) e un filtro LLM sulle tabelle.

Scrive dati/4_finali/valutazione_ricerca.csv, valutazione_join.csv e valutazione_filtro.csv.
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "comune"))
from cerca import QUERY
from dati import DATI, leggi_csv, scrivi_csv
from llm import chiedi

ANNOTAZIONI, FINALI = DATI / "annotazioni", DATI / "4_finali"
CONTENUTO = {
    "titolo_inglese": "titoli di film in inglese", "titolo_animazione": "titoli di film di animazione in inglese",
    "titolo_italiano": "titoli di film in italiano", "originale_italiani": "titoli originali di film italiani",
    "regia": "nomi dei registi di ogni film", "musiche": "nomi dei compositori delle musiche di ogni film",
    "anno": "anno di uscita di ogni film",
}
SCHEMA = {"type": "object", "properties": {"motivo": {"type": "string"}, "join_sensato": {"type": "boolean"}},
          "required": ["motivo", "join_sensato"]}


def etichetta(riga, colonna, proposta):
    return int(riga[colonna] or riga[proposta])


def misure(veri_positivi, positivi, veri):
    p = veri_positivi / positivi if positivi else 0
    r = veri_positivi / veri if veri else 0
    return {"precision": f"{p:.3f}", "recall": f"{r:.3f}", "f1": f"{2 * p * r / (p + r) if p + r else 0:.3f}"}


def quanto_identifica(film, colonna, scegli):
    """Quota di valori della colonna che stanno in un film solo: vicina a 1 se la colonna fa da chiave."""
    conta = Counter(v for f in film if scegli(f) for v in set(f[colonna].split("|")) if v)
    return sum(n == 1 for n in conta.values()) / len(conta)


def filtro_llm(r):
    prompt = f"""Ho una tabella con una riga per ogni film. La sua colonna "{r['query']}" contiene {CONTENUTO[r['query']]}.
Voglio unirla (join) a una tabella di Wikipedia che ha alcuni valori uguali nella colonna "{r['colonna']}".

Pagina: {r['tabella'].split('/')[-1].split('?')[0]}
Colonna del join: {r['colonna']}
Altre colonne: {r['altre_colonne']}
Due righe di esempio: {r['righe_di_esempio']}

Il join è sensato solo se ogni riga di Wikipedia che si unisce a un film parla proprio di quel film, \
e quindi le altre colonne sono informazioni su quel film.
Rispondi con un motivo di una frase e poi join_sensato."""
    return int(chiedi("4_arricchimento", prompt, SCHEMA)["join_sensato"])


def main():
    tabelle, coppie = leggi_csv(ANNOTAZIONI / "ann_tabelle.csv"), leggi_csv(ANNOTAZIONI / "ann_join.csv")
    if any(not r["sensato"] for r in tabelle) or any(not r["corretto"] for r in coppie):
        print("ATTENZIONE: etichette proposte da un LLM, non ancora verificate da una persona.")

    veri = [etichetta(r, "sensato", "sensato_proposto") for r in tabelle]
    ricerca = []
    for q in dict.fromkeys(r["query"] for r in tabelle):
        righe = [(r, v) for r, v in zip(tabelle, veri) if r["query"] == q]
        ricerca.append({"query": q, "tabelle": len(righe),
                        "stessa_entita": sum(int(r["stessa_entita_proposta"]) for r, _ in righe),
                        "join_sensati": sum(v for _, v in righe),
                        "precision_10": f"{sum(v for _, v in righe) / len(righe):.2f}"})

    # Il campione prende 60 accettati e 60 scartati: ogni coppia pesa quanto quelle che rappresenta
    peso = {"1": len(leggi_csv(FINALI / "join.csv")) / 60, "0": len(leggi_csv(FINALI / "join_scartati.csv")) / 60}
    giuste = [(r["unito"], peso[r["unito"]]) for r in coppie if etichetta(r, "corretto", "corretto_proposto")]
    tutte_giuste = sum(p for _, p in giuste)
    unite_giuste = sum(p for u, p in giuste if u == "1")
    join = [{"regola": "solo titolo"} | misure(tutte_giuste, 60 * sum(peso.values()), tutte_giuste),
            {"regola": "titolo e conferma"} | misure(unite_giuste, 60 * peso["1"], tutte_giuste)]

    film = leggi_csv(DATI / "3_integrati/integrata.csv")
    chiavi = {q: quanto_identifica(film, *QUERY[q]) for q in QUERY}
    for r in ricerca:
        r["quota_valori_unici"] = f"{chiavi[r['query']]:.2f}"
    da_chiave = [int(chiavi[r["query"]] >= 0.9) for r in tabelle]
    risposte = [filtro_llm(r) for r in tabelle]
    guidato = [a and b for a, b in zip(da_chiave, risposte)]  # LLM guidato: giudica solo le tabelle che passano il vincolo
    filtro = [{"filtro": "nessuno"} | misure(sum(veri), len(veri), sum(veri)),
              {"filtro": "llm"} | misure(sum(a and b for a, b in zip(risposte, veri)), sum(risposte), sum(veri)),
              {"filtro": "colonna chiave"} | misure(sum(a and b for a, b in zip(da_chiave, veri)), sum(da_chiave), sum(veri)),
              {"filtro": "chiave e poi llm"} | misure(sum(a and b for a, b in zip(guidato, veri)), sum(guidato), sum(veri))]

    for nome, righe in (("ricerca", ricerca), ("join", join), ("filtro", filtro)):
        print(nome.upper())
        for r in righe:
            print(" ", r)
        scrivi_csv(FINALI / f"valutazione_{nome}.csv", righe)


if __name__ == "__main__":
    main()
