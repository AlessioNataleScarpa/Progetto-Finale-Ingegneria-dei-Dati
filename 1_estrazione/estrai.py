"""Wrapper XPath: dalle pagine in dati/html/ ai CSV in dati/1_estratti/.

Uso: python 1_estrazione/estrai.py
Non usa la rete. I valori restano grezzi e le colonne hanno i nomi del sito:
allinearle e normalizzarle è compito della fase 2.
"""
import csv
import gzip

from lxml import html

from scarica import DATI, leggi_lista, percorso_html

# Ogni campo si aggancia alla sua etichetta nella pagina, non alla posizione.
CS = '//div[normalize-space(b)="Titolo:"]/../div[normalize-space(b)="{}:"]/span'
MP = '//div[contains(@class,"scheda")]/dl/dt[normalize-space()="{}"]/following-sibling::dd[1]'
MP_INCASSI = (
    '//section[contains(@class,"section-scheda--accoglienza")]'
    '//dt[normalize-space()="{}"]/following-sibling::dd[1]'
)

# sito -> colonna -> (XPath, True se il campo è una lista di valori)
WRAPPER = {
    "comingsoon": {
        "Titolo": (CS.format("Titolo"), False),
        "Titolo originale": (CS.format("Titolo originale"), False),
        "Data di uscita": (CS.format("Data di uscita"), False),
        "Genere": (CS.format("Genere"), True),
        "Anno": (CS.format("Anno"), False),
        "Regia": (CS.format("Regia"), True),
        "Attori": (CS.format("Attori"), True),
        "Paese": (CS.format("Paese"), True),
        "Durata": (CS.format("Durata"), False),
        "Distribuzione": (CS.format("Distribuzione"), False),
        "Sceneggiatura": (CS.format("Sceneggiatura"), True),
        "Fotografia": (CS.format("Fotografia"), True),
        "Montaggio": (CS.format("Montaggio"), True),
        "Musiche": (CS.format("Musiche"), True),
        "Produzione": (CS.format("Produzione"), False),
    },
    "movieplayer": {
        "Titolo": ('//h1[contains(@class,"title")]/text()[normalize-space()][1]', False),
        "Titolo originale": (MP.format("Titolo originale"), False),
        "Titolo internazionale": (MP.format("Titolo internazionale"), False),
        "Data di uscita": (MP.format("Data di uscita"), True),
        "Genere": (MP.format("Genere"), True),
        "Anno": (MP.format("Anno"), False),
        "Regia": (MP.format("Regia"), True),
        "Paese": (MP.format("Paese"), True),
        "Durata": (MP.format("Durata"), False),
        "Distribuzione": (MP.format("Distribuzione"), False),
        # Nel riquadro del cast c'è anche chi dirige, con ruolo "Regia".
        "Cast": (
            '//section[contains(@class,"section-scheda--cast")]'
            '//div[contains(@class,"grid-cast__name")]'
            '[not(normalize-space(*[contains(@class,"fst-italic")])="Regia")]'
            '/*[contains(@class,"fw-bold")]',
            True,
        ),
        "Budget": (MP_INCASSI.format("Budget"), False),
        "Incassi in italia": (MP_INCASSI.format("Incassi in italia"), False),
        "Incassi in USA": (MP_INCASSI.format("Incassi in USA"), False),
        "Incassi internazionali": (MP_INCASSI.format("Incassi internazionali"), False),
    },
}


def pulisci(testo):
    return " ".join(testo.split())


def valori(nodo):
    """Elementi di una lista: un link è un valore intero, il testo libero si divide alle virgole."""
    for testo in nodo.xpath(".//text()"):
        if testo.getparent().tag == "a" and testo.is_text:
            yield pulisci(testo)
        else:
            yield from map(pulisci, testo.split(","))


def estrai(pagina, campi):
    doc = html.fromstring(pagina, parser=html.HTMLParser(encoding="utf-8"))
    riga = {}
    for colonna, (xpath, lista) in campi.items():
        nodi = doc.xpath(xpath)
        if lista:
            riga[colonna] = "|".join(dict.fromkeys(v for n in nodi for v in valori(n) if v))
        elif nodi:
            riga[colonna] = pulisci(nodi[0] if isinstance(nodi[0], str) else nodi[0].text_content())
        else:
            riga[colonna] = ""
    return riga


def main():
    schede = leggi_lista()
    for sito, campi in WRAPPER.items():
        righe, scartate = [], []
        for r in schede:
            file = percorso_html(r["record_id"])
            if not r["record_id"].startswith(sito + ":") or not file.exists():
                continue
            riga = estrai(gzip.decompress(file.read_bytes()), campi)
            if riga["Titolo"]:
                righe.append(r | riga)
            else:
                scartate.append(r["url"])
        uscita = DATI / "1_estratti" / f"estratti_{sito}.csv"
        with uscita.open("w", encoding="utf-8", newline="") as f:
            scrittore = csv.DictWriter(f, ["record_id", "url", *campi], lineterminator="\n")
            scrittore.writeheader()
            scrittore.writerows(righe)
        print(f"\n{sito}: {len(righe)} film in {uscita.name}, {len(scartate)} pagine senza titolo")
        for url in scartate:
            print(f"  scartata {url}")
        for colonna in campi if righe else []:
            piene = sum(bool(r[colonna]) for r in righe)
            print(f"  {colonna:<24}{piene:>5} ({piene / len(righe):.0%})")


if __name__ == "__main__":
    main()
