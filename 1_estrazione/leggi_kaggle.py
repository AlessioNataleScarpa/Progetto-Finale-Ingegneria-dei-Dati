"""Porta il dataset Kaggle nello stesso formato dei siti: dati/1_estratti/estratti_kaggle.csv.

Uso: python 1_estrazione/leggi_kaggle.py
I nomi delle colonne restano quelli di Kaggle; le celle JSON diventano liste separate da "|".
"""
import ast
import csv
from concurrent.futures import ProcessPoolExecutor

from scarica import DATI

ANNO_MINIMO = 1959  # i siti partono dal 1960, con un anno di tolleranza
CAST = 10  # Kaggle elenca anche decine di comparse
JSON = ("belongs_to_collection", "genres", "production_companies", "production_countries",
        "spoken_languages")
TROUPE = {  # colonna -> mansioni in credits.csv
    "director": {"Director"},
    "screenplay": {"Screenplay", "Writer"},
    "director_of_photography": {"Director of Photography"},
    "editor": {"Editor"},
    "original_music_composer": {"Original Music Composer"},
}


def nomi(testo):
    """I campi "name" di una cella JSON (scritta con la sintassi di Python)."""
    dati = ast.literal_eval(testo) if testo else []
    dati = [dati] if isinstance(dati, dict) else dati
    return "|".join(dict.fromkeys(d["name"].strip() for d in dati if d["name"].strip()))


def leggi_troupe(riga):
    troupe = ast.literal_eval(riga["crew"])
    persone = sorted(ast.literal_eval(riga["cast"]), key=lambda p: p["order"])
    uscita = {"cast": "|".join(dict.fromkeys(p["name"] for p in persone[:CAST]))}
    for colonna, mansioni in TROUPE.items():
        uscita[colonna] = "|".join(dict.fromkeys(p["name"] for p in troupe if p["job"] in mansioni))
    return riga["id"], uscita


def leggi(nome):
    with (DATI / "esterni" / nome).open(encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def main():
    csv.field_size_limit(10**8)
    film = {}
    for r in leggi("movies_metadata.csv"):
        anno = (r["release_date"] or "")[:4]
        # Le righe rotte hanno colonne spostate: id non numerico o celle mancanti.
        if None in r.values() or not r["id"].isdigit() or not anno.isdigit():
            continue
        if int(anno) >= ANNO_MINIMO:
            film.setdefault(r["id"], r)  # gli id ripetuti sono copie: tengo la prima
    crediti = {}
    da_leggere = [r for r in leggi("credits.csv") if r["id"] in film]
    with ProcessPoolExecutor() as pool:
        for numero, troupe in pool.map(leggi_troupe, da_leggere, chunksize=500):
            crediti.setdefault(numero, troupe)

    originali = [c for c in next(iter(film.values())) if c != "id"]
    uscita = DATI / "1_estratti" / "estratti_kaggle.csv"
    with uscita.open("w", encoding="utf-8", newline="") as f:
        colonne = ["record_id", "url", *originali, "cast", *TROUPE]
        scrittore = csv.DictWriter(f, colonne, lineterminator="\n", restval="")
        scrittore.writeheader()
        for numero, r in film.items():
            riga = {c: " ".join(r[c].split()) for c in originali}
            riga |= {c: nomi(r[c]) for c in JSON} | crediti.get(numero, {})
            scrittore.writerow({"record_id": f"kaggle:{numero}",
                                "url": f"https://www.themoviedb.org/movie/{numero}"} | riga)
    print(f"{len(film)} film in {uscita.name}, {len(film.keys() - crediti.keys())} senza troupe")


if __name__ == "__main__":
    main()
