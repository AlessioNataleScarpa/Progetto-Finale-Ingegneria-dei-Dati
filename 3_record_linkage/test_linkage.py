"""Uso: python -m pytest 3_record_linkage"""
from abbina import regole, uno_a_uno
from blocking import per_anno_regia, per_titolo
from film import confronta, crea
from integra import raggruppa


def film(id_, titolo, anno, regia="", cast="", durata=""):
    return crea({"record_id": id_, "titolo_it": titolo, "titolo_originale": "", "titolo_en": "",
                 "anno": anno, "regia": regia, "cast": cast, "durata_min": durata})


SPIRITED = film("a:1", "Sen to Chihiro", "2001", "Hayao Miyazaki", "", "125")


def test_regole():
    def esito(a, b):
        return regole(confronta(a, b))

    psycho = film("a:2", "Psycho", "1960", "Alfred Hitchcock", "Anthony Perkins", "109")
    assert esito(psycho, film("b:2", "PSYCHO", "1960", "Alfred Hitchcock", "Anthony Perkins", "109"))
    assert not esito(psycho, film("b:3", "Psycho", "1998", "Gus Van Sant", "Vince Vaughn", "104"))
    assert esito(SPIRITED, film("b:1", "千と千尋の神隠し", "2001", "Hayao Miyazaki", "Rumi Hiiragi", "125"))
    assert not esito(SPIRITED, film("b:4", "Mei", "2002", "Hayao Miyazaki", "", "13"))


def test_blocking():
    altri = [film("b:1", "Spirited Away", "2002", "Hayao Miyazaki"), film("b:2", "Sen to Chihiro!", "1950", "X Y")]
    assert per_anno_regia([SPIRITED], altri) == {("a:1", "b:1")}
    assert ("a:1", "b:2") in per_titolo([SPIRITED], altri)


def test_uno_a_uno():
    punti = {("a:1", "b:1"): 0.9, ("a:1", "b:2"): 0.8, ("a:2", "b:2"): 0.7, ("a:1", "c:1"): 0.6}
    assert uno_a_uno(punti) == {("a:1", "b:1"), ("a:1", "c:1")}


def test_un_record_per_sorgente():
    punti = {("a:1", "b:1"): 0.9, ("b:1", "c:1"): 0.8, ("a:2", "c:1"): 0.7}
    gruppi = raggruppa(punti, ["a:1", "a:2", "b:1", "c:1"])
    assert sorted(sorted(g) for g in gruppi) == [["a:1", "b:1", "c:1"], ["a:2"]]
