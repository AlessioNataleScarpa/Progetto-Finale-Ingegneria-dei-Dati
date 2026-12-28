"""Aggiunge alla tabella integrata gli attributi presi da alcune tabelle di Wikipedia.

Titolo uguale non basta: serve una conferma da anno o regia, o che il titolo sia di un solo film.
Scrive in dati/4_finali/: integrata_finale.csv, join.csv, join_scartati.csv, colonne_wikipedia.csv.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from rapidfuzz import fuzz

sys.path.append(str(Path(__file__).resolve().parents[1] / "comune"))
from dati import DATI, leggi_csv, scrivi_csv, semplifica

FINALI = DATI / "4_finali"
TITOLI = ("titolo_en", "titolo_originale", "titolo_it")

# nome: (pezzo dell'id, colonna del titolo, dell'anno, della regia, {nuovo attributo: colonna})
TABELLE = {
    "golden_globe_musica": ("Golden_Globe_Award_for_Best_Original_Score", 1, 0, None,
                            {"compositore": 2, "esito": 2}),
    "oscar_miglior_film": ("List_of_presenters_of_Best_Picture", 3, 1, None, {"cerimonia": 0, "consegnato_da": 2}),
    "supereroi": ("List_of_American_superhero_films", 1, 0, 3, {"editore_fumetto": 2, "incassi_mondo_usd": 5}),
    "david_miglior_film": ("David_di_Donatello_for_Best_Film", 1, None, 2, {"titolo_inglese": 0}),
    "film_3d": ("List_of_3D_films", 0, None, None, {"ripresa": 1, "formato": 2}),
    "animazione_cgi": ("List_of_computer-animated_films", 0, None, None, {"studio": 1, "paese": 2}),
}


def chiave(titolo):
    return " ".join(re.sub(r"[\W_]+", " ", semplifica(titolo)).split())


def valori(film, colonna):
    return {v for nome, cella in film.items() if nome.startswith(colonna + "__") for v in cella.split("|") if v}


def anni_della_riga(riga, col_titolo, col_anno):
    """Anni nella cella, oppure nel nome della pagina collegata: 'Hamlet_(1996_film)'."""
    if col_anno is not None and (anni := re.findall(r"\b(?:18|19|20)\d\d\b", riga[col_anno][0])):
        return {int(a) for a in anni}
    return {int(a) for a in re.findall(r"_\((\d{4})_[^)]*film\)", riga[col_titolo][1])}


def controlla(film, omonimi, anni, regia):
    """(punti, motivo) per un film con lo stesso titolo della riga di Wikipedia."""
    anni_film = {int(a) for a in valori(film, "anno")}
    if anni and anni_film:
        scarto = min(abs(a - b) for a in anni for b in anni_film)
        return (2 - scarto, "anno" if scarto == 0 else "anno ±1") if scarto <= 1 else (0, "anno diverso")
    if regia:
        # 85: tollera i refusi ("Sydeny Sibilia") ma non un'altra persona
        uguale = any(fuzz.partial_ratio(chiave(r), chiave(regia)) >= 85 for r in valori(film, "regia"))
        return int(uguale), "regia" if uguale else "regia diversa"
    return int(omonimi == 1), "titolo unico" if omonimi == 1 else "più film con questo titolo"


def pulisci(nome, attributo, testo):
    if attributo == "esito":
        return "vinto" if "*" in testo else "candidato"
    if attributo == "compositore":  # "Jones, QuincyQuincy Jones" -> "Quincy Jones"
        testo = re.sub(r"([^,;&*]+), ([^,;&*]+?)(?=\2 \1)", "", testo).replace("*", "")
    if attributo == "incassi_mondo_usd":
        cifre = re.match(r"\$([\d,]+)", testo)
        return cifre[1].replace(",", "") if cifre else ""
    return "" if testo.strip() in {"-", "–", "N/A", "TBA"} else " ".join(testo.replace("|", "/").split())


def carica_tabelle():
    with open(FINALI / "tabelle_wikipedia.jsonl", encoding="utf-8") as f:
        return [json.loads(riga) for riga in f]


def main():
    film = leggi_csv(DATI / "3_integrati/integrata.csv")
    per_titolo = defaultdict(list)
    for f in film:
        for k in {chiave(t) for c in TITOLI for t in valori(f, c)} - {""}:
            per_titolo[k].append(f)

    tabelle = carica_tabelle()
    nuovi = defaultdict(lambda: defaultdict(list))  # entity_id -> colonna -> valori
    accettati, scartati, dizionario = [], [], []
    for nome, (pezzo, col_titolo, col_anno, col_regia, attributi) in TABELLE.items():
        for t in (t for t in tabelle if pezzo in t["id"]):
            for a, c in attributi.items():
                dizionario.append({"colonna": f"{a}__wikipedia_{nome}", "tabella": t["id"],
                                   "colonna_wikipedia": t["intestazioni"][c]})
            for numero, riga in enumerate(t["righe"]):
                candidati = per_titolo.get(chiave(riga[col_titolo][0]), [])
                anni = anni_della_riga(riga, col_titolo, col_anno)
                regia = riga[col_regia][0] if col_regia is not None else ""
                esiti = [(f, *controlla(f, len(candidati), anni, regia)) for f in candidati]
                migliore = max((punti for _, punti, _ in esiti), default=0)
                pari = sum(punti == migliore for _, punti, _ in esiti)
                for f, punti, motivo in esiti:
                    ok = punti == migliore > 0 and pari == 1
                    if punti and not ok:
                        motivo = "due film altrettanto probabili" if punti == migliore else "un altro film ha l'anno esatto"
                    (accettati if ok else scartati).append({
                        "entity_id": f["entity_id"], "tabella_breve": nome, "tabella": t["id"], "riga": numero,
                        "titolo_wikipedia": riga[col_titolo][0], "anno_wikipedia": "/".join(map(str, sorted(anni))),
                        "titolo_film": " / ".join(sorted(valori(f, "titolo_en") | valori(f, "titolo_it"))),
                        "anno_film": "/".join(sorted(valori(f, "anno"))), "motivo": motivo})
                    if ok:
                        for a, c in attributi.items():
                            valore = pulisci(nome, a, riga[c][0])
                            celle = nuovi[f["entity_id"]][f"{a}__wikipedia_{nome}"]
                            if valore and valore not in celle:
                                celle.append(valore)

    colonne = list(dict.fromkeys(d["colonna"] for d in dizionario))
    scrivi_csv(FINALI / "integrata_finale.csv",
               [f | {c: "|".join(nuovi[f["entity_id"]][c]) if f["entity_id"] in nuovi else "" for c in colonne} for f in film])
    scrivi_csv(FINALI / "join.csv", accettati)
    scrivi_csv(FINALI / "join_scartati.csv", scartati)
    scrivi_csv(FINALI / "colonne_wikipedia.csv", dizionario)

    si, no = (Counter(r["tabella_breve"] for r in righe) for righe in (accettati, scartati))
    for nome in TABELLE:
        print(f"{nome}: {si[nome]} righe unite, {no[nome]} scartate")
    con_valori = sum(any(celle.values()) for celle in nuovi.values())
    print(f"{len(nuovi)} film uniti, {con_valori} con almeno un valore nuovo, {len(colonne)} colonne nuove; motivi degli scarti:",
          dict(Counter(r["motivo"] for r in scartati)))


if __name__ == "__main__":
    main()
