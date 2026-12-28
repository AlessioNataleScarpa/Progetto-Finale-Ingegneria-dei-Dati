"""Applica il mapping verificato e porta i valori nel formato comune.

Uso: python 2_allineamento/normalizza.py
Il mapping è dati/annotazioni/ann_mapping.csv, quello controllato a mano: così un errore
dell'allineamento automatico viene misurato da valuta_allineamento.py ma non rovina le fasi dopo. Scrive dati/2_allineati/allineati_<sorgente>.csv.
"""
import csv
import re

from allinea import MESI, QUI
from dati import DATI, SORGENTI, leggi_csv

NUMERO_MESE = {m: i for i, m in enumerate(MESI.split(), 1)}
MOLTIPLICATORI = {"milioni": 10**6, "miliardi": 10**9}
# In questi campi i siti usano la virgola per separare più valori.
CON_VIRGOLE = {"produzione"}
SOCIETA = r",\s+(?!(?:inc|ltd|llc|l\.l\.c|s\.?p\.?a|s\.?r\.?l|co)\b)(?![^(]*\))"


def anno(testo):
    trovato = re.match(r"(19|20)\d\d", testo)
    return trovato[0] if trovato else ""


def data_italiana(testo):
    """'17 Ottobre 2003 (USA)|28 Novembre 2003 (Italia)' -> '2003-11-28'. Senza paese vale l'Italia."""
    for giorno, mese, anno_, paese in re.findall(r"(\d{1,2}) ([a-z]+) (\d{4})(?: \(([^)|]*))?", testo.casefold()):
        if paese in ("", "italia") and mese in NUMERO_MESE:
            return f"{anno_}-{NUMERO_MESE[mese]:02}-{int(giorno):02}"
    return ""


def durata(testo):
    trovato = re.match(r"\d+", testo)
    return trovato[0].lstrip("0") if trovato else ""


def dollari(testo):
    """Solo importi in dollari, o senza valuta come in Kaggle. Zero significa "non noto"."""
    if grande := re.fullmatch(r"([\d.]+(?:,\d+)?) (milioni|miliardi) \$", testo):
        return str(round(float(grande[1].replace(".", "").replace(",", ".")) * MOLTIPLICATORI[grande[2]]))
    if intero := re.fullmatch(r"\$? ?(\d{1,3}(?:[.,]\d{3})+|\d+)(?: \(stimato\))?", testo):
        return re.sub(r"\D", "", intero[1]).lstrip("0")
    return ""


FORMATI = {"anno": anno, "data_uscita_it": data_italiana, "durata_min": durata,
           "budget_usd": dollari, "incassi_mondo_usd": dollari}


def normalizza(colonna, testo, traduzioni):
    if colonna in FORMATI:
        return FORMATI[colonna](testo)
    valori = testo.split("|")
    if colonna in CON_VIRGOLE:
        valori = [v for parte in valori for v in re.split(SOCIETA, parte, flags=re.IGNORECASE)]
    if colonna in traduzioni:
        # KeyError voluto: un paese o un genere nuovo va aggiunto alla tabella, non perso.
        valori = [traduzioni[colonna][v] for v in valori if v]
    return "|".join(dict.fromkeys(v.strip() for v in valori if v.strip()))


def main():
    colonne = [a["nome"] for a in leggi_csv(QUI / "schema_mediato.csv")]
    traduzioni = {}
    for r in leggi_csv(QUI / "valori_comuni.csv"):
        traduzioni.setdefault(r["colonna"], {})[r["valore"]] = r["valore_comune"]
    mapping = leggi_csv(DATI / "annotazioni" / "ann_mapping.csv")
    for sorgente in SORGENTI:
        origine = {m["colonna_comune"]: m["colonna_sorgente"] for m in mapping 
                   if m["sorgente"] == sorgente and m["colonna_comune"]}
        persi = dict.fromkeys(colonne, 0)
        with (DATI / "2_allineati" / f"allineati_{sorgente}.csv").open("w", encoding="utf-8", newline="") as f:
            scrittore = csv.writer(f, lineterminator="\n")
            scrittore.writerow(["record_id", "url", *colonne])
            righe = leggi_csv(DATI / "1_estratti" / f"estratti_{sorgente}.csv")
            for r in righe:
                nuova = {c: normalizza(c, r[origine[c]], traduzioni) if c in origine else "" for c in colonne}
                for c in origine:
                    persi[c] += bool(r[origine[c]]) and not nuova[c]
                # I siti omettono il titolo originale quando è uguale a quello italiano.
                if sorgente != "kaggle":
                    nuova["titolo_originale"] = nuova["titolo_originale"] or nuova["titolo_it"]
                scrittore.writerow([r["record_id"], r["url"], *nuova.values()])
        print(sorgente, len(righe), "film; valori presenti ma non convertiti:", {c: n for c, n in persi.items() if n})


if __name__ == "__main__":
    main()
