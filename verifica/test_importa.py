import pytest
from importa import applica, unisci


def consegna(chi, giorno, **risposte):
    return {"chi": chi, "data": f"2026-12-{giorno}", "risposte": risposte}


def test_conta_il_file_piu_recente_di_ogni_persona():
    unite = unisci([consegna("A", 30, coppie={"a|b": 1}), consegna("A", 29, coppie={"a|b": 0})])
    assert unite["coppie"] == {"a|b": (1, "A")}


def test_due_persone_in_disaccordo_fermano_tutto():
    with pytest.raises(ValueError, match="mettetevi d'accordo"):
        unisci([consegna("A", 29, coppie={"a|b": 1}), consegna("B", 29, coppie={"a|b": 0})])


def test_estrazione_segna_solo_i_campi_sbagliati():
    righe = [{"record_id": "s:1", "colonna": c, "esito": "ok", "valore_corretto": "", "annotatore": "Claude (da verificare)"}
             for c in ("Titolo", "Anno")]
    cambiate = applica("estrazione", righe, {"s:1": ({"Anno": "1971"}, "A")})
    assert [(r["esito"], r["valore_corretto"], r["annotatore"]) for r in righe] == [("ok", "", "A"), ("no", "1971", "A")]
    assert len(cambiate) == 1


def test_la_risposta_non_tocca_la_proposta_e_i_valori_strani_sono_rifiutati():
    riga = {"record_id_a": "a", "record_id_b": "b", "match_proposto": "0", "match": "", "verificato_da": ""}
    assert applica("coppie", [riga], {"a|b": (1, "A")}) and riga["match"] == "1" and riga["match_proposto"] == "0"
    for caso, valore in (("a|b", 2), ("x|y", 1)):
        with pytest.raises(ValueError):
            applica("coppie", [riga], {caso: (valore, "A")})
