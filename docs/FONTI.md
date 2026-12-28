# Fonti e licenze

| Sorgente | Dove | Licenza o condizioni |
|---|---|---|
| **The Movies Dataset** (Rounak Banik, versione 7) | [Kaggle](https://www.kaggle.com/datasets/rounakbanik/the-movies-dataset) | **CC0: Public Domain**, letta nei metadati ufficiali di Kaggle il 28/12/2026 |
| **ComingSoon** | [comingsoon.it](https://www.comingsoon.it) | nessuna licenza aperta; robots.txt permette le schede film; nessun divieto di estrazione trovato |
| **Movieplayer** | [movieplayer.it](https://movieplayer.it) | come sopra |
| **Tabelle di Wikipedia** (dataset `tables` del progetto Mentor) | [GitLab](https://gitlab.com/Rm3UofA/Mentor/Datasets) | fornito dal docente; i testi di Wikipedia sono CC BY-SA. Le 59 tabelle in `dati/4_finali/tabelle_wikipedia.jsonl` e le colonne `__wikipedia_` ne sono un estratto, con la stessa licenza |

Il dataset Kaggle raccoglie dati di TMDB. Attribuzione richiesta da TMDB: *This product uses the TMDb API but is not endorsed or certified by TMDb.*

Le pagine HTML dei due siti restano in locale e non sono ripubblicate. Ogni riga estratta conserva l'URL della scheda.

## File Kaggle usati

Scaricare lo zip dalla pagina Kaggle e mettere in `dati/esterni/` solo questi due file:

| File | SHA-256 |
|---|---|
| `movies_metadata.csv` | `37ec322786b136a24604564e55160be75f8937546f11cb1a990076971fa895fd` |
| `credits.csv` | `b968359c8e77aebcb7329608378b3b11cc1834726e157aae934bc89f291458ec` |

Problemi già noti in `movies_metadata.csv`, da gestire nella fase 2:

- 6 righe rotte su 45.466, da scartare;
- 30 righe con `id` ripetuto;
- budget e incassi mancanti (vuoti o `0`) in circa l'80% dei film dal 1960 al 2016;
- `revenue` non è sempre l'incasso mondiale: per *Le ali della libertà* vale 28,3 milioni, che su Movieplayer sono gli "Incassi in USA".
