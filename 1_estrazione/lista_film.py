"""Sceglie quali film scaricare e scrive dati/lista_film.csv (record_id,url).

Uso: python 1_estrazione/lista_film.py [--per-anno N]

ComingSoon: i film più popolari di ogni anno, dalle pagine /film/<anno>/.
Movieplayer: le schede della sitemap con lo stesso titolo nell'URL, più quelle
con un titolo che inizia allo stesso modo (sequel e omonimi: le coppie difficili).

Il confronto tra URL serve solo a decidere cosa scaricare: NON è il record linkage
e non va usato come verità per valutarlo.
"""
import argparse
import csv
import random
import re

from lxml import etree, html

from scarica import LISTA, Sito

COMINGSOON = "https://www.comingsoon.it"
MOVIEPLAYER = "https://movieplayer.it"
ANNI = range(1960, 2017)  # il dump di Wikipedia è di ottobre 2016
LUNGHEZZA_MINIMA = 6  # sotto, "inizia allo stesso modo" pesca titoli a caso


def chiave(slug):
    """'l-avventura' (ComingSoon) e 'lavventura' (Movieplayer) diventano uguali."""
    return re.sub(r"[^a-z0-9]", "", slug.lower())


def film_comingsoon(pagina):
    """URL delle schede nell'elenco di un anno, senza i film dei riquadri laterali."""
    doc = html.fromstring(pagina)
    link = doc.xpath('//a[contains(@class,"box-office")][starts-with(@href,"/film/")]/@href')
    return list(dict.fromkeys(COMINGSOON + h for h in link))


def abbina(url_comingsoon, url_movieplayer):
    """Schede Movieplayer con titolo uguale (prima) o che inizia allo stesso modo (dopo)."""
    chiavi = [(chiave(re.search(r"/film/(.+)_\d+/$", u)[1]), u) for u in url_movieplayer]
    cercate = {chiave(u.split("/")[-4]) for u in url_comingsoon}
    uguali = [u for k, u in chiavi if k in cercate]
    lunghe = tuple(c for c in cercate if len(c) >= LUNGHEZZA_MINIMA)
    simili = [u for k, u in chiavi if k not in cercate and k.startswith(lunghe)]
    return uguali, simili


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--per-anno", type=int, default=18, help="film per anno (massimo 18, una pagina)")
    per_anno = ap.parse_args().per_anno

    sito = Sito(COMINGSOON)
    comingsoon = []
    for anno in ANNI:
        risposta = sito.get(f"{COMINGSOON}/film/{anno}/")
        risposta.raise_for_status()
        comingsoon += film_comingsoon(risposta.content)[:per_anno]
    comingsoon = list(dict.fromkeys(comingsoon))

    risposta = Sito(MOVIEPLAYER).get(f"{MOVIEPLAYER}/sitemap/sitemap-film.xml")
    risposta.raise_for_status()
    sitemap = etree.fromstring(risposta.content).xpath("//*[local-name()='loc']/text()")
    schede = [u for u in sitemap if re.search(r"/film/.+_\d+/$", u)]
    uguali, simili = abbina(comingsoon, schede)

    righe = [(f"comingsoon:{u.split('/')[-3]}", u) for u in comingsoon]
    righe += [(f"movieplayer:{re.search(r'_(\d+)/$', u)[1]}", u) for u in uguali + simili]
    random.Random(42).shuffle(righe)  # così anche uno scarico parziale copre tutti gli anni
    with LISTA.open("w", encoding="utf-8", newline="") as f:
        scrittore = csv.writer(f, lineterminator="\n")
        scrittore.writerow(["record_id", "url"])
        scrittore.writerows(righe)
    print(f"comingsoon: {len(comingsoon)} film")
    print(f"movieplayer: {len(uguali)} con lo stesso titolo, {len(simili)} con titolo simile")


if __name__ == "__main__":
    main()
