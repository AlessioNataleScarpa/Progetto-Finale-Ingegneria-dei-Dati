"""Uso: python -m pytest 2_allineamento"""
from allinea import Colonna, decidi_insieme, tipo_di
from normalizza import data_italiana, dollari, normalizza


def colonna(sorgente, nome, tipo="testo", mediana=None):
    return Colonna(sorgente, nome, tipo, mediana, (), frozenset())


SCHEMA = [
    {"nome": "titolo", "tipi": "testo", "minimo": "", "massimo": ""},
    {"nome": "originale", "tipi": "testo", "minimo": "", "massimo": ""},
    {"nome": "durata", "tipi": "numero", "minimo": "40", "massimo": "300"},
]


def risolvi(punti):
    colonne = list(dict.fromkeys(c for c, _ in punti))
    return decidi_insieme(colonne, SCHEMA, {(c, a["nome"]): punti.get((c, a["nome"]), 0)
                                            for c in colonne for a in SCHEMA})


def test_cardinalita_massimizza_il_totale():
    a, b = colonna("s", "A"), colonna("s", "B")
    # A preferisce di poco "titolo", ma B può avere solo quello: conviene spostare A.
    scelte = risolvi({(a, "titolo"): 0.9, (a, "originale"): 0.8, (b, "titolo"): 0.85})
    assert scelte == {a: "originale", b: "titolo"}


def test_tipo_e_ordine_di_grandezza():
    testo, voti = colonna("s", "T"), colonna("s", "V", "numero", 6.0)
    assert risolvi({(testo, "durata"): 1.0, (voti, "durata"): 1.0}) == {testo: None, voti: None}


def test_stesso_nome_stesso_attributo():
    a, b = colonna("s1", "Titolo"), colonna("s2", "titolo")
    scelte = risolvi({(a, "titolo"): 1.0, (b, "titolo"): 0.6, (b, "originale"): 0.8})
    assert scelte == {a: "titolo", b: "titolo"}


def test_tipi():
    assert tipo_di(["93 Min"]) == "durata"
    assert tipo_di(["1994"]) == "anno"
    assert tipo_di(["4,8 milioni €"]) == "denaro_eur"


def test_date():
    assert data_italiana("17 Ottobre 2003 (USA)|28 Novembre 2003 (Italia)") == "2003-11-28"
    assert data_italiana("4 Dicembre 2024 (Italia|Streaming)") == "2024-12-04"
    assert data_italiana("27 marzo 2025") == "2025-03-27"
    assert data_italiana("nd (Italia)|3 Marzo 2010 (nuova uscita ITA)") == ""


def test_importi():
    assert dollari("$ 114.000 (stimato)") == "114000"
    assert dollari("$28,000,000 (stimato)") == "28000000"
    assert dollari("836,8 milioni $") == "836800000"
    assert dollari("1,1 miliardi $") == "1100000000"
    assert dollari("€7,000,000 (stimato)") == dollari("0") == ""


def test_liste():
    assert normalizza("produzione", "CORONA (PARIGI, ROMA), Mikona Inc., Ltd.", {}) == "CORONA (PARIGI, ROMA)|Mikona Inc., Ltd."
    assert normalizza("generi", "Comico|Commedia|Foreign", {"generi": {
        "Comico": "Commedia", "Commedia": "Commedia", "Foreign": ""}}) == "Commedia"
