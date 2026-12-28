"""Sceglie quali coppie di film confrontare, con due strategie più la loro unione.

Uso: python 3_record_linkage/blocking.py

anno_regia  stesso cognome di un regista e anno uguale o vicino (±1)
titolo      i 10 film dal titolo più simile, contando i gruppi di 3 lettere in comune
"""
from collections import defaultdict

from sklearn.feature_extraction.text import TfidfVectorizer

from film import COPPIE_DI_SORGENTI, DATI, carica
from dati import scrivi_csv

VICINI = 10


def per_anno_regia(film_a, film_b):
    blocchi = defaultdict(set)
    for b in film_b:
        for regista in b.regia:
            blocchi[regista.split()[-1], b.anno].add(b.id)
    return {(a.id, b) for a in film_a for regista in a.regia for anno in (a.anno - 1, a.anno, a.anno + 1)
            for b in blocchi.get((regista.split()[-1], anno), ())}


def per_titolo(film_a, film_b):
    titoli_a = [(f.id, t) for f in film_a for t in sorted(f.titoli)]
    titoli_b = [(f.id, t) for f in film_b for t in sorted(f.titoli)]
    pesi = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 3)).fit([t for _, t in titoli_a + titoli_b])
    simili = (pesi.transform([t for _, t in titoli_a]) @ pesi.transform([t for _, t in titoli_b]).T).tocsr()
    punteggi = defaultdict(dict)
    for i, (a, _) in enumerate(titoli_a):
        riga = simili[i]
        # Un film ha al massimo 3 titoli: tra i 3 * VICINI titoli migliori ci sono almeno VICINI film.
        for posto in riga.data.argsort(kind="stable")[::-1][:3 * VICINI]:
            j, punti = riga.indices[posto], riga.data[posto]
            b = titoli_b[j][0]
            punteggi[a][b] = max(punti, punteggi[a].get(b, 0))
    return {(a, b) for a, vicini in punteggi.items()
            for b in sorted(vicini, key=lambda x: (-vicini[x], x))[:VICINI]}


def candidati(film):
    """{strategia: insieme di coppie (id_a, id_b)}"""
    uscita = {"anno_regia": set(), "titolo": set()}
    for sa, sb in COPPIE_DI_SORGENTI:
        uscita["anno_regia"] |= per_anno_regia(film[sa], film[sb])
        uscita["titolo"] |= per_titolo(film[sa], film[sb])
    return uscita


def main():
    film = carica()
    trovate = candidati(film)
    possibili = sum(len(film[a]) * len(film[b]) for a, b in COPPIE_DI_SORGENTI)
    tutte = trovate["anno_regia"] | trovate["titolo"]
    scrivi_csv(DATI / "3_integrati" / "candidati.csv", [
        {"record_id_a": a, "record_id_b": b, **{s: int((a, b) in trovate[s]) for s in trovate}}
        for a, b in sorted(tutte)])
    for nome, coppie in {**trovate, "unione": tutte}.items():
        print(f"{nome}: {len(coppie)} coppie su {possibili}, reduction ratio {1 - len(coppie) / possibili:.5f}")


if __name__ == "__main__":
    main()
