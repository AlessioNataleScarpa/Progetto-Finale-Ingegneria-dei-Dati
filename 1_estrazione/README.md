# Fase 1: estrazione

| Passo | Comando | Legge | Scrive |
|---|---|---|---|
| 1. Lista | `python 1_estrazione/lista_film.py` | elenchi per anno e sitemap | `dati/lista_film.csv` |
| 2. Scarico | `python 1_estrazione/scarica.py` | la lista | `dati/html/<sito>/<id>.html.gz` |
| 3. Wrapper | `python 1_estrazione/estrai.py` | le pagine salvate, senza rete | `dati/1_estratti/estratti_<sito>.csv` |

La lista è già nella repo: **usate quella**, così abbiamo tutti gli stessi film.

- **Scarico completo:** 1026 schede ComingSoon e 570 Movieplayer, almeno 35 minuti con una richiesta ogni 2 secondi per sito. Se si interrompe, basta rilanciarlo.
- **Regole rispettate:** robots.txt, pausa tra le richieste, stop se il sito risponde 403, 429 o 503.
- **Perché XPath e non un LLM:** in entrambi i siti ogni campo ha un'etichetta fissa ("Durata", "Regia"). Il wrapper è gratuito, veloce e ripetibile.
- **Valori grezzi:** le colonne hanno i nomi del sito e i valori non sono normalizzati. Le liste usano `|`.
- **"Titolo originale" vuoto** di solito significa uguale al titolo italiano: si completa nella fase 2.

**Attenzione:** la lista sceglie le schede Movieplayer in base al titolo nell'URL. Serve a decidere cosa scaricare, **non** è una verità per valutare il record linkage. Inoltre favorisce i film con lo stesso titolo sui due siti: va detto nella relazione. 108 schede Movieplayer sono di film successivi al 2016, omonimi o sequel.

**Kaggle:** `python 1_estrazione/leggi_kaggle.py` porta il dataset nello stesso formato dei siti.

## Valutazione

`python 1_estrazione/valuta_estrazione.py` calcola precision e recall per attributo da `dati/annotazioni/ann_estrazione.csv` (25 pagine per sito, 750 celle, scelte da `campione_annotazione.py`) e scrive `dati/1_estratti/valutazione.csv`.

| Sito | Precision | Recall |
|---|---|---|
| ComingSoon, tutti i campi | 1,000 | 0,974 |
| ComingSoon, solo `Titolo originale` | 1,000 | 0,609 |
| Movieplayer, tutti i campi | 1,000 | 1,000 |

- **L'unico errore:** quando il titolo originale è uguale a quello italiano, ComingSoon lo scrive solo nella testata e il wrapper non lo legge. Su tutte le 1026 pagine, dove manca nella scheda la testata ripete il titolo (291) o non dice nulla (140): la copia fatta nella fase 2 non perde informazione.
- **Non corretto di proposito:** cambiare il wrapper dopo aver visto il campione renderebbe ottimista la misura.
- **Attenzione:** le etichette sono state proposte da un LLM (Claude), leggendo le pagine salvate, e **vanno verificate da una persona** ([istruzioni](../dati/annotazioni/README.md)).
