"""Sceglie 300 coppie di film da annotare a mano: dati/annotazioni/ann_coppie.csv.

Uso: python 3_record_linkage/campione_coppie.py

Le coppie vengono dai due blocking più un terzo criterio (almeno due attori in comune, anno
±1), così si può scoprire se i blocking perdono qualcosa. Per ogni coppia di sorgenti ne
prende 100, da cinque gruppi. Le difficili sono i primi tre:
orfani          segnali in contrasto e nessuno dei due film ha una corrispondenza facile:
                qui stanno i veri match nascosti ("8 1/2" e "8½")
titolo_diverso  stesse persone e anno, ma uno dei due ha già una corrispondenza facile altrove
titolo_uguale   altre persone o altro anno: i remake
a_favore        titolo, persone e anno d'accordo
altre           il resto
"""
import random
from collections import defaultdict

from blocking import candidati
from film import COPPIE_DI_SORGENTI, DATI, carica, confronta
from dati import scrivi_csv

QUANTE = {"orfani": 35, "titolo_diverso": 12, "titolo_uguale": 13, "a_favore": 30, "altre": 10}
DIFFICILI = {"orfani", "titolo_diverso", "titolo_uguale"}


def per_cast(film_a, film_b):
    blocchi = defaultdict(set)
    for b in film_b:
        for attore in b.cast:
            blocchi[attore, b.anno].add(b.id)
    comuni = defaultdict(int)
    for a in film_a:
        for attore in a.cast:
            for anno in (a.anno - 1, a.anno, a.anno + 1):
                for b in blocchi.get((attore, anno), ()):
                    comuni[a.id, b] += 1
    return {coppia for coppia, n in comuni.items() if n >= 2}


def gruppo(c):
    titolo = c["titolo"] >= 0.9
    vicine = max(c["regia"] or 0, c["cast"] or 0) >= 0.5 and c["scarto_anno"] <= 1
    if vicine:
        return "a_favore" if titolo else "titolo_diverso"
    return "titolo_uguale" if titolo else "altre"


def main():
    film = carica()
    per_id = {f.id: f for lista in film.values() for f in lista}
    trovate = candidati(film)
    caso = random.Random(42)
    righe = []
    for sa, sb in COPPIE_DI_SORGENTI:
        coppie = {(a, b) for s in trovate.values() for a, b in s if a.startswith(sa) and b.startswith(sb)}
        gruppi = defaultdict(list)
        for a, b in sorted(coppie | per_cast(film[sa], film[sb])):
            gruppi[gruppo(confronta(per_id[a], per_id[b]))].append((a, b))
        sistemati = {f for coppia in gruppi["a_favore"] for f in coppia}
        for nome in ("titolo_diverso", "titolo_uguale"):
            gruppi["orfani"] += [c for c in gruppi[nome] if not sistemati & set(c)]
            gruppi[nome] = [c for c in gruppi[nome] if sistemati & set(c)]
        print(sa, sb, {g: len(gruppi[g]) for g in QUANTE})
        for nome, quante in QUANTE.items():
            for a, b in caso.sample(gruppi[nome], quante):
                righe.append({"record_id_a": a, "record_id_b": b, "difficile": int(nome in DIFFICILI),
                              "match_proposto": "", "match": "", "nota": "", "verificato_da": "",
                              "url_a": per_id[a].riga["url"], "url_b": per_id[b].riga["url"]})
    # "x": se il file esiste contiene le annotazioni fatte a mano, non va sovrascritto.
    scrivi_csv(DATI / "annotazioni" / "ann_coppie.csv", righe, "x")
    print(len(righe), "coppie da annotare")


if __name__ == "__main__":
    main()
