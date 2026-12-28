"""Collega ogni colonna delle sorgenti a una colonna dello schema mediato, con cinque metodi.

Uso: python 2_allineamento/allinea.py

semplice             somiglianza di nomi e valori, senza LLM
semplice_vincoli     gli stessi punteggi, più il ragionamento sui vincoli
llm                  il modello decide una colonna alla volta
reasonalign          gli indizi del modello, più il ragionamento sui vincoli
reasonalign_misto    media tra indizi semplici e indizi del modello, più i vincoli
                     (aggiunto dopo aver visto gli errori di reasonalign: il suo F1 è ottimista)

La variante di ReasonAlign (HW1) tiene l'idea centrale del paper: il modello dà solo indizi,
la decisione la prende un risolutore che guarda tutte le colonne insieme. Differenze: i
concetti sono fissati dallo schema mediato invece di emergere dai dati, quindi non serve far
inventare i nomi al modello.
"""
import random
import re
import statistics
import sys
from dataclasses import dataclass
from pathlib import Path

from rapidfuzz import fuzz

QUI = Path(__file__).resolve().parent
sys.path.append(str(QUI.parent / "comune"))
import llm  # noqa: E402
from dati import DATI, SORGENTI, leggi_csv, scrivi_csv, semplifica  # noqa: E402

SOGLIA = 0.5  # sotto, la colonna resta senza corrispondenza; fissata prima di guardare i risultati
MESI = "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre"
TIPI = [  # il primo che corrisponde vince
    ("anno", r"(19|20)\d\d"),
    ("data", r"\d{4}-\d\d-\d\d|(\d{1,2} )?(%s)( \d{4})?( \(.*\))?|nd \(.*\)" % MESI.replace(" ", "|")),
    ("durata", r"\d+ min"),
    ("denaro_eur", r".*€.*"),
    ("denaro_usd", r".*\$.*"),
    ("numero", r"\d+([.,]\d+)?"),
    ("testo", r".*"),
]


@dataclass(frozen=True)
class Colonna:
    sorgente: str
    nome: str
    tipo: str
    mediana: float | None
    campione: tuple
    valori: frozenset


def tipo_di(valori):
    conteggi = {}
    for v in valori:
        tipo = next(t for t, schema in TIPI if re.fullmatch(schema, v.casefold()))
        conteggi[tipo] = conteggi.get(tipo, 0) + 1
    return max(conteggi, key=conteggi.get)


def carica_colonne():
    colonne = []
    for sorgente in SORGENTI:
        righe = leggi_csv(DATI / "1_estratti" / f"estratti_{sorgente}.csv")
        for nome in list(righe[0])[2:]:  # le prime due sono record_id e url
            valori = [v for r in righe for v in r[nome].split("|") if v not in ("", "0", "0.0")]
            campione = random.Random(42).sample(valori, min(500, len(valori)))
            tipo = tipo_di(campione)
            numeri = [float(m[0]) for v in campione if (m := re.match(r"\d+(\.\d+)?", v))]
            mediana = statistics.median(numeri) if tipo in ("numero", "durata") else None
            colonne.append(Colonna(sorgente, nome, tipo, mediana,
                                   tuple(v[:80] for v in dict.fromkeys(campione))[:8],
                                   frozenset(map(semplifica, valori))))
    return colonne


def compatibile(colonna, attributo):
    """Vincolo su tipo, unità di misura e ordine di grandezza."""
    if colonna.tipo not in attributo["tipi"].split("|"):
        return False
    if colonna.mediana is None or not attributo["minimo"]:
        return True
    return float(attributo["minimo"]) <= colonna.mediana <= float(attributo["massimo"])


# --- Indizi: punteggio da 0 a 1 per ogni coppia (colonna, attributo) ---

def indizi_semplici(colonne, schema):
    indizi = {}
    for c in colonne:
        for a in schema:
            nomi = fuzz.token_sort_ratio(c.nome.lower().replace("_", " "), a["nome"].replace("_", " ")) / 100
            esempi = [semplifica(e) for e in a["esempi"].split("|")]
            valori = sum(e in c.valori for e in esempi) / len(esempi)
            indizi[c, a["nome"]] = max(nomi, valori)
    return indizi


def chiedi_llm(colonna, schema):
    attributi = "\n".join(
        f"- {a['nome']}: {a['descrizione']}. Esempi: {', '.join(a['esempi'].split('|')[:4])}" for a in schema)
    prompt = f"""Devi integrare tabelle di film che vengono da sorgenti diverse.

Colonna da analizzare
- sorgente: {SORGENTI[colonna.sorgente]}
- nome: {colonna.nome}
- valori di esempio: {'; '.join(colonna.campione)}

Attributi dello schema comune
{attributi}

Descrivi in una frase cosa contiene la colonna. Poi indica gli attributi con lo stesso significato, al massimo tre, con una confidenza da 0 a 1. Se nessun attributo ha lo stesso significato, lascia l'elenco vuoto."""
    formato = {
        "type": "object", "required": ["descrizione", "candidati"],
        "properties": {
            "descrizione": {"type": "string"},
            "candidati": {"type": "array", "maxItems": 3, "items": {
                "type": "object", "required": ["attributo", "confidenza"],
                "properties": {"attributo": {"type": "string", "enum": [a["nome"] for a in schema]},
                               "confidenza": {"type": "number", "minimum": 0, "maximum": 1}}}}},
    }
    return llm.chiedi("2_allineamento", prompt, formato)


def indizi_llm(colonne, schema):
    """(confidenze dichiarate, confidenze unite alla vicinanza tra le descrizioni)"""
    risposte = {c: chiedi_llm(c, schema) for c in colonne}
    vettori_attributi = llm.vettori("2_allineamento", [a["descrizione"] for a in schema])
    vettori_colonne = llm.vettori("2_allineamento", [risposte[c]["descrizione"] for c in colonne])
    dichiarati, uniti = {}, {}
    for c, vc in zip(colonne, vettori_colonne):
        confidenze = {}
        for x in risposte[c]["candidati"]:
            confidenze[x["attributo"]] = max(x["confidenza"], confidenze.get(x["attributo"], 0))
        for a, va in zip(schema, vettori_attributi):
            confidenza = confidenze.get(a["nome"], 0)
            vicinanza = max(0, sum(x * y for x, y in zip(vc, va)))
            dichiarati[c, a["nome"]] = confidenza
            uniti[c, a["nome"]] = 0.7 * confidenza + 0.3 * vicinanza
    return dichiarati, uniti


# --- Decisione ---

def decidi_da_sole(colonne, schema, indizi):
    """Ogni colonna sceglie il suo attributo migliore, senza guardare le altre."""
    scelte = {}
    for c in colonne:
        migliore = max(schema, key=lambda a: indizi[c, a["nome"]])["nome"]
        scelte[c] = migliore if indizi[c, migliore] >= SOGLIA else None
    return scelte


def decidi_insieme(colonne, schema, indizi):
    """Risolutore R2-L ridotto: l'assegnazione con più indizi tra quelle che rispettano i vincoli.

    1. Equivalenza: colonne con lo stesso nome in sorgenti diverse ricevono lo stesso attributo.
    2. Compatibilità: tipo, unità e ordine di grandezza devono andare d'accordo.
    3. Cardinalità: in una sorgente, un attributo può avere una sola colonna.
    "Nessun attributo" è sempre ammesso e vale quanto la soglia.
    """
    gruppi = {}
    for c in colonne:
        gruppi.setdefault((c.nome.lower(), c.tipo), []).append(c)
    gruppi = list(gruppi.values())
    domini = []
    for g in gruppi:
        dominio = [(SOGLIA * len(g), None)]
        for a in schema:
            punti = sum(indizi[c, a["nome"]] for c in g)
            if punti >= SOGLIA * len(g) and all(compatibile(c, a) for c in g):
                dominio.append((punti, a["nome"]))
        domini.append(sorted(dominio, key=lambda d: (-d[0], d[1] or "~")))
    # Prima le colonne più sicure: la ricerca trova subito soluzioni buone e scarta il resto.
    ordine = sorted(range(len(gruppi)), key=lambda i: (-domini[i][0][0], i))
    ottimismo = [0.0]
    for i in reversed(ordine):
        ottimismo.append(ottimismo[-1] + domini[i][0][0])
    ottimismo.reverse()
    migliore = [-1.0, {}]

    def cerca(passo, punti, occupati, scelte):
        if punti + ottimismo[passo] <= migliore[0]:
            return
        if passo == len(ordine):
            migliore[:] = [punti, dict(scelte)]
            return
        i = ordine[passo]
        for valore, nome in domini[i]:
            posti = {(c.sorgente, nome) for c in gruppi[i]} if nome else set()
            if not posti & occupati:
                scelte[i] = nome
                cerca(passo + 1, punti + valore, occupati | posti, scelte)

    cerca(0, 0.0, frozenset(), {})
    return {c: migliore[1][i] for i, g in enumerate(gruppi) for c in g}


def main():
    schema = leggi_csv(QUI / "schema_mediato.csv")
    colonne = carica_colonne()
    semplici = indizi_semplici(colonne, schema)
    dichiarati, uniti = indizi_llm(colonne, schema)
    misti = {k: (semplici[k] + uniti[k]) / 2 for k in uniti}
    metodi = {
        "semplice": decidi_da_sole(colonne, schema, semplici),
        "semplice_vincoli": decidi_insieme(colonne, schema, semplici),
        "llm": decidi_da_sole(colonne, schema, dichiarati),
        "reasonalign": decidi_insieme(colonne, schema, uniti),
        "reasonalign_misto": decidi_insieme(colonne, schema, misti),
    }
    scrivi_csv(DATI / "2_allineati" / "mapping_metodi.csv", [
        {"sorgente": c.sorgente, "colonna_sorgente": c.nome, "tipo": c.tipo, "mediana": c.mediana,
         **{nome: scelte[c] or "" for nome, scelte in metodi.items()}} for c in colonne])
    print(f"{len(colonne)} colonne, risultati in mapping_metodi.csv")


if __name__ == "__main__":
    main()
