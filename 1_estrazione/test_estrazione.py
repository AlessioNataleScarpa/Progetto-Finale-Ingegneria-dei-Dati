"""Pagine minime scritte a mano, con la stessa struttura di quelle vere."""
from estrai import WRAPPER, estrai
from lista_film import abbina, film_comingsoon

PAGINA_COMINGSOON = """
<div><div><b>Durata:</b> <span>999 min</span></div></div>
<div>
  <div class="p"><b>Titolo:</b> <span>Città di prova</span></div>
  <div class="p"><b>Durata:</b> <span>135 min</span></div>
  <div class="p"><b>Regia:</b> <span><a>Rossi, Jr.</a>, Anna Bianchi, <a>Ugo Neri</a></span></div>
  <div class="p"><b>Paese:</b> <span>USA, Gran Bretagna</span></div>
</div>"""

PAGINA_MOVIEPLAYER = """
<h1 class="title lh-1"> Città di prova <small class="year">1994</small></h1>
<div class="scheda border p-3"><dl>
  <dt>Titolo internazionale</dt><dd>Test City</dd>
  <dt>Data di uscita</dt><dd> nd (Italia) <br>14 Ottobre 1994 (USA) </dd>
  <dt>Durata</dt><dd>142 Min</dd>
</dl></div>
<section class="section-scheda section-scheda--cast">
  <div class="grid-cast__name"><a class="link fw-bold">Anna Bianchi</a><span class="fst-italic">Lei</span></div>
  <div class="grid-cast__name"><span class="fw-bold">Ugo Neri</span></div>
  <div class="grid-cast__name"><a class="link fw-bold">Rossi</a><span class="fst-italic">Regia</span></div>
</section>
<section class="section-scheda section-scheda--accoglienza">
  <dl><dt>Incassi in italia</dt><dd>10,7 milioni €</dd></dl>
</section>"""


def test_comingsoon():
    r = estrai(PAGINA_COMINGSOON.encode(), WRAPPER["comingsoon"])
    assert r["Titolo"] == "Città di prova"
    assert r["Durata"] == "135 min"  # quella della scheda, non quella dell'intestazione
    assert r["Regia"] == "Rossi, Jr.|Anna Bianchi|Ugo Neri"
    assert r["Paese"] == "USA|Gran Bretagna"
    assert r["Titolo originale"] == ""


def test_movieplayer():
    r = estrai(PAGINA_MOVIEPLAYER.encode(), WRAPPER["movieplayer"])
    assert r["Titolo"] == "Città di prova"
    assert r["Titolo internazionale"] == "Test City"
    assert r["Data di uscita"] == "nd (Italia)|14 Ottobre 1994 (USA)"
    assert r["Cast"] == "Anna Bianchi|Ugo Neri"
    assert r["Incassi in italia"] == "10,7 milioni €"
    assert r["Budget"] == ""


def test_lista():
    pagina = '<a class="cards box-office film" href="/film/l-avventura/7/scheda/"></a>' \
             '<a class="cards" href="/film/altro/8/scheda/"></a>'
    trovati = film_comingsoon(pagina)
    assert trovati == ["https://www.comingsoon.it/film/l-avventura/7/scheda/"]
    mp = [f"https://movieplayer.it/film/{s}/" for s in ("lavventura_1", "lavventura-2_2", "psycho_3")]
    assert abbina(trovati, mp) == ([mp[0]], [mp[1]])


def test_precision_e_recall():
    from valuta_estrazione import conta

    casi = [("98 min", "ok", ""), ("", "ok", ""), ("98 min", "no", "89 min"), ("", "no", "89 min"), ("98 min", "no", "")]
    righe = [{"record_id": "sito:1", "colonna": "Durata", "valore_estratto": v, "esito": e, "valore_corretto": c}
             for v, e, c in casi]
    assert conta(righe)["sito", "Durata"] == [1, 3, 3]
