"""Riporta in dati/annotazioni le risposte scaricate da verifica.html.

Uso: python verifica/importa.py verifica_Tizio.json verifica_Caio.json ...
Se un file non è valido, o due persone hanno risposto in modo diverso allo stesso caso, non scrive nulla.
"""
import json
import sys
from pathlib import Path

QUI = Path(__file__).resolve().parent
sys.path.append(str(QUI.parent / "comune"))
from dati import DATI, leggi_csv, scrivi_csv  # noqa: E402

# fase: colonne che formano l'identificatore, colonna della risposta, colonna della proposta, colonna del nome
FASI = {
    "estrazione": (["record_id"], None, None, "annotatore"),
    "mapping": (["sorgente", "colonna_sorgente"], "colonna_comune", "colonna_comune", "verificato_da"),
    "coppie": (["record_id_a", "record_id_b"], "match", "match_proposto", "verificato_da"),
    "tabelle": (["query", "posto"], "sensato", "sensato_proposto", "verificato_da"),
    "join": (["tabella", "riga", "entity_id"], "corretto", "corretto_proposto", "verificato_da"),
}
DOPO = """1_estrazione/valuta_estrazione.py 2_allineamento/valuta_allineamento.py 2_allineamento/normalizza.py
3_record_linkage/blocking.py 3_record_linkage/valuta_linkage.py 3_record_linkage/valuta_gemini.py
3_record_linkage/integra.py
4_arricchimento/arricchisci.py 4_arricchimento/valuta_arricchimento.py""".split()


def unisci(consegne):
    """{fase: {id: (risposta, chi)}}. Di ogni persona conta solo il file più recente."""
    ultime = {c["chi"]: c for c in sorted(consegne, key=lambda c: c["data"])}
    unite, contrasti = {f: {} for f in FASI}, []
    for chi, consegna in ultime.items():
        for fase, risposte in consegna["risposte"].items():
            for caso, risposta in risposte.items():
                prima = unite[fase].setdefault(caso, (risposta, chi))
                if prima[0] != risposta:
                    contrasti.append(f"{fase} {caso}: {prima[1]} dice {prima[0]!r}, {chi} dice {risposta!r}")
    if contrasti:
        raise ValueError("Risposte diverse sullo stesso caso, mettetevi d'accordo:\n" + "\n".join(contrasti))
    return unite


def applica(fase, righe, risposte, colonne_comuni=()):
    """Scrive le risposte nelle righe e restituisce quelle in cui la persona ha cambiato la proposta."""
    chiavi, risposta, proposta, nome = FASI[fase]
    noti = {}
    for r in righe:
        noti.setdefault("|".join(r[k] for k in chiavi), []).append(r)
    if sconosciuti := set(risposte) - set(noti):
        raise ValueError(f"{fase}: casi che non esistono nel CSV: {sorted(sconosciuti)[:5]}")
    cambiate = []
    for caso, (valore, chi) in risposte.items():
        if fase == "estrazione":
            if sbagliate := set(valore) - {r["colonna"] for r in noti[caso]}:
                raise ValueError(f"estrazione {caso}: campi sconosciuti {sbagliate}")
            for r in noti[caso]:
                nuovo = {"esito": "no" if r["colonna"] in valore else "ok", "valore_corretto": valore.get(r["colonna"], "")}
                if any(r[k] != v for k, v in nuovo.items()):
                    cambiate.append(f"{caso} {r['colonna']}: {r['esito']} {r['valore_corretto']!r} -> {nuovo['esito']} {nuovo['valore_corretto']!r}")
                r.update(nuovo | {nome: chi})
            continue
        ammessi = {"", *colonne_comuni} if fase == "mapping" else {0, 1}
        if valore not in ammessi:
            raise ValueError(f"{fase} {caso}: risposta non valida {valore!r}")
        r = noti[caso][0]
        if r[proposta] != str(valore):
            cambiate.append(f"{caso}: {r[proposta] or 'nessuna'} -> {valore if valore != '' else 'nessuna'}")
        r.update({risposta: str(valore), nome: chi})
    return cambiate


def main():
    consegne = [json.loads(Path(p).read_text(encoding="utf-8")) for p in sys.argv[1:]]
    if not consegne:
        sys.exit(__doc__)
    unite = unisci(consegne)
    schema = [r["nome"] for r in leggi_csv(QUI.parent / "2_allineamento" / "schema_mediato.csv")]
    pronte = {}
    for fase, risposte in unite.items():
        righe = leggi_csv(DATI / "annotazioni" / f"ann_{fase}.csv")
        cambiate, nome = applica(fase, righe, risposte, schema), FASI[fase][3]
        pronte[fase] = righe
        fatte = sum(bool(r[nome]) and "da verificare" not in r[nome] for r in righe)
        print(f"{fase}: {fatte} righe verificate su {len(righe)}, {len(cambiate)} diverse da prima")
        print(*("   " + c for c in cambiate), sep="\n", end="\n" if cambiate else "")
    usate = [(r["sorgente"], r["colonna_comune"]) for r in pronte["mapping"] if r["colonna_comune"]]
    if doppie := {u for u in usate if usate.count(u) > 1}:
        sys.exit(f"Mapping: due colonne nella stessa colonna comune {doppie}. Non ho scritto nulla.")
    for fase, righe in pronte.items():
        scrivi_csv(DATI / "annotazioni" / f"ann_{fase}.csv", righe)
    print("\nOra, nell'ordine:", *(f"  python {c}" for c in DOPO), sep="\n")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError) as e:
        sys.exit(f"Non ho scritto nulla. {e}")
