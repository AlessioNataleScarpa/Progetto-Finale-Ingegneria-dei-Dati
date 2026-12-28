"""Costruisce la tabella unica con il metodo "cascata" (vedi abbina.py).

Uso: python 3_record_linkage/integra.py
Scrive coppie.csv, entita.csv e integrata.csv in dati/3_integrati/.
"""
from abbina import allena, per_modello, per_regole, punteggio, scelte_comem
from dati import DATI, SORGENTI, leggi_csv, scrivi_csv
from film import carica, confronta


def raggruppa(punti, tutti):
    """Unisce i record collegati, partendo dalle coppie più sicure, con al massimo un record per sorgente."""
    gruppo = {r: {r} for r in tutti}
    for a, b in sorted(punti, key=lambda c: (-punti[c], c)):
        ga, gb = gruppo[a], gruppo[b]
        if ga is gb or {r.split(":")[0] for r in ga} & {r.split(":")[0] for r in gb}:
            continue
        ga |= gb
        for r in gb:
            gruppo[r] = ga
    return {id(g): g for g in gruppo.values()}.values()


def main():
    film = carica()
    per_id = {f.id: f for lista in film.values() for f in lista}
    candidate = [(r["record_id_a"], r["record_id_b"]) for r in leggi_csv(DATI / "3_integrati" / "candidati.csv")]
    annotate = leggi_csv(DATI / "annotazioni" / "ann_coppie.csv")
    modello = allena([confronta(per_id[r["record_id_a"]], per_id[r["record_id_b"]]) for r in annotate],
                     [int(r["match"] or r["match_proposto"]) for r in annotate])
    confronti = {(a, b): confronta(per_id[a], per_id[b]) for a, b in candidate}
    regole, appreso = per_regole(confronti), per_modello(modello, confronti)
    decise_da_llm = scelte_comem(regole ^ appreso, confronti, per_id)
    accettate = (regole & appreso) | decise_da_llm
    punti = {c: punteggio(confronti[c]) for c in accettate}
    scrivi_csv(DATI / "3_integrati" / "coppie.csv", [
        {"record_id_a": a, "record_id_b": b, "metodo": "llm" if (a, b) in decise_da_llm else "concordi",
         "punteggio": f"{punti[a, b]:.3f}"}
        for a, b in sorted(accettate)])

    posto = {s: i for i, s in enumerate(SORGENTI)}
    gruppi = [sorted(g, key=lambda r: posto[r.split(":")[0]])
              for g in raggruppa(punti, per_id)]
    gruppi.sort(key=lambda g: (posto[g[0].split(":")[0]], g))
    entita = [(f"F{i:05}", g) for i, g in enumerate(gruppi, 1)]
    scrivi_csv(DATI / "3_integrati" / "entita.csv", [
        {"entity_id": e, "record_id": r} for e, g in entita for r in g])

    # Una colonna per sorgente: i valori diversi restano tutti e la provenienza è nel nome.
    colonne = [c for c in next(iter(per_id.values())).riga if c not in ("record_id", "url")]
    piene = [(c, s) for c in colonne for s in SORGENTI if any(f.riga[c] for f in film[s])]
    righe = []
    for e, g in entita:
        presenti = {r.split(":")[0]: per_id[r].riga for r in g}
        riga = {"entity_id": e, **{f"record_id__{s}": presenti.get(s, {}).get("record_id", "") for s in SORGENTI}}
        righe.append(riga | {f"{c}__{s}": presenti.get(s, {}).get(c, "") for c, s in piene})
    scrivi_csv(DATI / "3_integrati" / "integrata.csv", righe)
    quante = {n: sum(len(g) == n for _, g in entita) for n in (3, 2, 1)}
    print(f"{len(regole ^ appreso)} coppie contese, {len(decise_da_llm)} confermate dal modello; "
          f"{len(accettate)} coppie, {len(entita)} film: {quante[3]} in tre sorgenti, "
          f"{quante[2]} in due, {quante[1]} in una sola")


if __name__ == "__main__":
    main()
