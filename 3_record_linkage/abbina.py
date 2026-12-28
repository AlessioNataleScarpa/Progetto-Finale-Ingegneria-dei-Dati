"""Decide se due film sono lo stesso, con cinque metodi.

regole      soglie scritte a mano
appreso     regressione logistica sulle coppie annotate
llm_coppia  il modello risponde sì o no su una coppia alla volta
comem       ComEM (HW2): si ordinano i candidati e il modello sceglie tra i primi 4, o nessuno
cascata     dove regole e appreso concordano si accetta, sulle coppie contese decide comem

Differenza da ComEM: nel paper il primo ordinamento lo fa un LLM di taglia media, qui lo fa un
punteggio calcolato, che è gratis. Il modello grande interviene solo sulla scelta finale.
"""
from collections import defaultdict

from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

import film  # noqa: F401  (aggiunge comune/ al percorso)
import llm

PRIMI = 4
FASE = "3_record_linkage"


def o(valore, se_manca):
    return se_manca if valore is None else valore


def punteggio(c):
    """Somiglianza da 0 a 1, solo per ordinare. Un dato mancante vale una via di mezzo."""
    return (0.4 * c["titolo"] + 0.2 * o(c["regia"], 0.5) + 0.15 * o(c["cast"], 0.5)
            + 0.15 * max(0, 1 - c["scarto_anno"] / 3) + 0.1 * max(0, 1 - o(c["scarto_durata"], 10) / 20))


def regole(c):
    if c["scarto_anno"] > 1:
        return False
    if c["titolo"] >= 0.9:  # un remake ha titolo uguale ma altre persone
        return c["regia"] is None or c["regia"] >= 0.5 or o(c["cast"], 0) >= 0.3
    # Titolo in un'altra lingua: servono stesso anno, stesso regista e quasi la stessa durata.
    return c["scarto_anno"] == 0 and o(c["regia"], 0) >= 0.5 and o(c["scarto_durata"], 99) <= 3


def vettore(c):
    return [c["titolo"], o(c["regia"], 0.5), o(c["cast"], 0.5), min(c["scarto_anno"], 5),
            min(o(c["scarto_durata"], 10), 30), c["regia"] is None, c["cast"] is None]


def allena(confronti, etichette):
    modello = make_pipeline(StandardScaler(), LogisticRegression())
    return modello.fit([vettore(c) for c in confronti], etichette)


def uno_a_uno(punti):
    """Tiene una coppia solo se è la migliore per tutti e due i film, dentro ogni coppia di sorgenti."""
    migliore = defaultdict(lambda: (-1.0, None))
    for (a, b), p in sorted(punti.items()):
        for chiave in ((a, b.split(":")[0]), (b, a.split(":")[0])):
            if p > migliore[chiave][0]:
                migliore[chiave] = (p, (a, b))
    return {(a, b) for a, b in punti
            if migliore[a, b.split(":")[0]][1] == migliore[b, a.split(":")[0]][1] == (a, b)}


def descrivi(film):
    r = film.riga
    titoli = " / ".join(dict.fromkeys(r[c] for c in ("titolo_it", "titolo_originale", "titolo_en") if r[c]))
    cast = ", ".join(r["cast"].split("|")[:5])
    return (f"titolo: {titoli}; anno: {r['anno']}; regia: {r['regia'].replace('|', ', ') or 'sconosciuta'}; "
            f"cast: {cast or 'sconosciuto'}; durata: {r['durata_min'] or 'sconosciuta'} min")


def llm_coppia(a, b):
    prompt = f"""Due schede descrivono lo stesso film? Attenzione: i titoli possono essere in lingue diverse; remake e seguiti sono film diversi; anno e durata possono variare di poco.

Scheda A: {descrivi(a)}
Scheda B: {descrivi(b)}"""
    formato = {"type": "object", "required": ["stesso_film"], "properties": {"stesso_film": {"type": "boolean"}}}
    return llm.chiedi(FASE, prompt, formato)["stesso_film"]


def comem(a, candidati):
    """Il candidato scelto dal modello, o None. I candidati arrivano già ordinati."""
    elenco = "\n".join(f"[{i}] {descrivi(b)}" for i, b in enumerate(candidati[:PRIMI], 1))
    prompt = f"""Quale candidato è lo stesso film della scheda data? Attenzione: i titoli possono essere in lingue diverse; remake e seguiti sono film diversi; anno e durata possono variare di poco. Rispondi con il numero del candidato, oppure 0 se nessuno è lo stesso film.

Scheda: {descrivi(a)}

Candidati:
{elenco}"""
    numeri = list(range(len(candidati[:PRIMI]) + 1))
    formato = {"type": "object", "required": ["scelta"], "properties": {"scelta": {"type": "integer", "enum": numeri}}}
    scelta = llm.chiedi(FASE, prompt, formato)["scelta"]
    return candidati[scelta - 1] if scelta else None


def scelte_comem(coppie, confronti, per_id):
    """Le coppie confermate da ComEM: il modello, partendo da a, ha scelto proprio b."""
    ordine = defaultdict(list)
    for (a, b), c in confronti.items():
        ordine[a, b.split(":")[0]].append((-punteggio(c), b))
    confermate = set()
    for a, b in sorted(coppie):
        scelto = comem(per_id[a], [per_id[x] for _, x in sorted(ordine[a, b.split(":")[0]])])
        if scelto and scelto.id == b:
            confermate.add((a, b))
    return confermate


def per_regole(confronti):
    return uno_a_uno({coppia: punteggio(c) for coppia, c in confronti.items() if regole(c)})


def per_modello(modello, confronti):
    punti = dict(zip(confronti, modello.predict_proba([vettore(c) for c in confronti.values()])[:, 1]))
    return uno_a_uno({coppia: p for coppia, p in punti.items() if p >= 0.5})
