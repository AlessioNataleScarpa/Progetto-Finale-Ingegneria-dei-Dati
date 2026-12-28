"""Valuta blocking e matching sulle coppie annotate (dati/annotazioni/ann_coppie.csv).

Uso: python 3_record_linkage/valuta_linkage.py
Finché la colonna "match" è vuota usa "match_proposto", e lo segnala.
"""
import time

from sklearn.model_selection import StratifiedGroupKFold

from abbina import allena, llm_coppia, per_modello, per_regole, scelte_comem
from dati import DATI, leggi_csv, scrivi_csv
from film import COPPIE_DI_SORGENTI, carica, confronta


def misure(previste, vere, coppie):
    tp = sum(c in previste and c in vere for c in coppie)
    dette, esistenti = sum(c in previste for c in coppie), sum(c in vere for c in coppie)
    p, r = tp / dette if dette else 0.0, tp / esistenti if esistenti else 0.0
    return {"precision": f"{p:.3f}", "recall": f"{r:.3f}", "f1": f"{2 * p * r / (p + r) if tp else 0:.3f}"}


def carica_annotazioni():
    righe = leggi_csv(DATI / "annotazioni" / "ann_coppie.csv")
    if not all(r["match"] for r in righe):
        print("ATTENZIONE: etichette proposte da un LLM, non ancora verificate da una persona.\n")
    return {(r["record_id_a"], r["record_id_b"]): (int(r["match"] or r["match_proposto"]), r["difficile"] == "1")
            for r in righe}


def previsioni_apprese(confronti, annotate):
    """Ogni coppia annotata è giudicata da un modello che non l'ha vista (5 parti)."""
    coppie = list(annotate)
    etichette = [annotate[c][0] for c in coppie]
    previste = set()
    parti = StratifiedGroupKFold(5, shuffle=True, random_state=42)
    for impara, prova in parti.split(coppie, etichette, [a for a, _ in coppie]):
        modello = allena([confronti[coppie[i]] for i in impara], [etichette[i] for i in impara])
        previste |= per_modello(modello, confronti) & {coppie[i] for i in prova}
    return previste


def main():
    film = carica()
    per_id = {f.id: f for lista in film.values() for f in lista}
    annotate = carica_annotazioni()
    vere = {c for c, (m, _) in annotate.items() if m}

    candidate = leggi_csv(DATI / "3_integrati" / "candidati.csv")
    possibili = sum(len(film[a]) * len(film[b]) for a, b in COPPIE_DI_SORGENTI)
    blocchi = {s: {(r["record_id_a"], r["record_id_b"]) for r in candidate if r[s] == "1"}
               for s in ("anno_regia", "titolo")}
    blocchi["unione"] = blocchi["anno_regia"] | blocchi["titolo"]
    righe = [{"strategia": s, "coppie": len(c), "pair_completeness": f"{len(vere & c) / len(vere):.3f}",
              "reduction_ratio": f"{1 - len(c) / possibili:.5f}"} for s, c in blocchi.items()]
    scrivi_csv(DATI / "3_integrati" / "valutazione_blocking.csv", righe)
    print("BLOCKING")
    for r in righe:
        print(" ", r)
    print("  match persi da tutti e due:", sorted(vere - blocchi["unione"]))

    # Il matching si valuta anche sulle coppie perse dal blocking, così gli errori restano separati.
    confronti = {(a, b): confronta(per_id[a], per_id[b]) for a, b in sorted(blocchi["unione"] | set(annotate))}
    previste = {
        "regole": per_regole(confronti) & set(annotate),
        "appreso": previsioni_apprese(confronti, annotate),
    }
    inizio = time.time()
    previste["llm_coppia"] = {(a, b) for a, b in annotate if llm_coppia(per_id[a], per_id[b])}
    previste["comem"] = scelte_comem(annotate, confronti, per_id)
    concordi, contese = previste["regole"] & previste["appreso"], previste["regole"] ^ previste["appreso"]
    previste["cascata"] = concordi | contese & previste["comem"]
    print(f"\nMATCHING (LLM: {time.time() - inizio:.0f} s)")
    righe = []
    for metodo, dette in previste.items():
        for gruppo, coppie in {"tutte": list(annotate), "difficili": [c for c in annotate if annotate[c][1]]}.items():
            righe.append({"metodo": metodo, "coppie": gruppo, "quante": len(coppie), **misure(dette, vere, coppie)})
            print(" ", righe[-1])
        for c in annotate:
            if (c in dette) != (c in vere):
                titoli = " | ".join(f"{per_id[x].riga['titolo_it'] or per_id[x].riga['titolo_en']} {per_id[x].anno}" for x in c)
                print("     ", "di troppo" if c in dette else "mancante ", *c, titoli)
    scrivi_csv(DATI / "3_integrati" / "valutazione_matching.csv", righe)


if __name__ == "__main__":
    main()
