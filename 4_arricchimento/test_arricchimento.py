from arricchisci import anni_della_riga, controlla, pulisci
from cerca import prime_tabelle
from leggi_tabelle import griglia


def film(anno="", regia=""):
    return {"anno__kaggle": anno, "regia__kaggle": regia}


def test_il_titolo_da_solo_non_basta():
    assert controlla(film("1997"), 2, {1997}, "") == (2, "anno")
    assert controlla(film("1996"), 2, {1997}, "") == (1, "anno ±1")
    assert controlla(film("1953"), 1, {1997}, "")[0] == 0
    assert controlla(film("1997"), 2, set(), "")[0] == 0
    assert controlla(film("1997"), 1, set(), "") == (1, "titolo unico")


def test_la_regia_tollera_i_refusi():
    assert controlla(film("2014", "Sydney Sibilia"), 1, set(), "Sydeny Sibilia")[0]
    assert not controlla(film("2008", "Antonello Grimaldi"), 1, set(), "Domenico Procacci")[0]


def test_anno_dalla_pagina_collegata():
    assert anni_della_riga([["Hamlet", "Hamlet_(1996_film)"]], 0, None) == {1996}
    assert anni_della_riga([["Wings", "Wings"], ["1927 / 1928", ""]], 0, 1) == {1927, 1928}


def test_pulizia():
    assert pulisci("", "compositore", "Jones, QuincyQuincy Jones") == "Quincy Jones"
    assert pulisci("", "esito", "Alan Menken *") == "vinto"
    assert pulisci("", "incassi_mondo_usd", "$35,626,525[2]") == "35626525"
    assert pulisci("", "incassi_mondo_usd", "Television film") == ""


def test_una_sola_colonna_per_tabella():
    colonne = [{"tableId": "a", "n": 1}, {"tableId": "a", "n": 2}, {"tableId": "b", "n": 3}]
    assert [c["n"] for c in prime_tabelle(colonne)] == [1, 3]


def test_griglia():
    def cella(riga, colonna, testo, testa=False):
        return {"Coordinates": {"row": riga, "column": colonna}, "cleanedText": testo, "isHeader": testa}
    testa, righe = griglia({"cells": [cella(0, 0, "Film", True), cella(0, 1, "Year", True), cella(1, 0, "Up")]})
    assert testa == ["Film", "Year"] and righe == [[["Up", ""], ["", ""]]]
