# Progetto finale di Ingegneria dei Dati: Film

Una tabella integrata di film costruita da un dataset pubblico e due siti web, poi arricchita con le tabelle di Wikipedia.

## Pipeline

```text
ComingSoon  ──┐
Movieplayer ──┴─► 1_estrazione ─► dati/1_estratti ──┐
CSV Kaggle  ──► leggi_kaggle.py ─► dati/1_estratti ──┤
                                                    ▼
                          2_allineamento (HW1) ─► dati/2_allineati
                                                    ▼
                       3_record_linkage (HW2) ─► dati/3_integrati
                                                    ▼
Dump Wikipedia ─────────► 4_arricchimento (HW5) ─► dati/4_finali
```

| Cartella | Cosa fa | Stato |
|---|---|---|
| [1_estrazione](1_estrazione) | wrapper XPath: dalle pagine web ai CSV | **fatta**: 1026 film da ComingSoon, 570 da Movieplayer; 750 celle da verificare a mano |
| [2_allineamento](2_allineamento) | stesse colonne per tutte le sorgenti | **fatta**; mapping di riferimento da verificare a mano |
| [3_record_linkage](3_record_linkage) | stesso film = stessa riga | **fatta**; 300 coppie da verificare a mano |
| [4_arricchimento](4_arricchimento) | ricerca in Wikipedia e join | **fatta**: 909 film arricchiti da 6 tabelle; giudizi da verificare a mano |

`comune/` contiene le funzioni usate da più fasi: lettura dei CSV e accesso al modello locale.

**Relazione e slide:** [Relazione.pdf](docs/relazione/Relazione.pdf) ([Word](docs/relazione/Relazione.docx)), [Slide.pptx](docs/slide/Slide.pptx) ([PDF](docs/slide/Slide.pdf)).

**Da fare a mano:** controllare le etichette con la [pagina di verifica](verifica/README.md).

**Chi fa cosa:** [docs/COMPITI.md](docs/COMPITI.md). **Fonti e licenze:** [docs/FONTI.md](docs/FONTI.md).

Le fasi **si parlano solo tramite i CSV in `dati/`**: ognuna legge la cartella della precedente e scrive nella propria. Il formato dei file è in [docs/PROPOSTA_COLONNE_E_CSV.md](docs/PROPOSTA_COLONNE_E_CSV.md).

## Avvio

Serve Python 3.11 o successivo. I CSV della fase 1 sono già nella repo: per usarli **non** serve riscaricare le pagine. I comandi qui sotto provano il wrapper su 25 schede per sito e **sovrascrivono** quei CSV.

```
pip install -r requirements.txt
python 1_estrazione/scarica.py --limite 25
python 1_estrazione/estrai.py
python -m pytest 1_estrazione
```

Senza `--limite` si scaricano tutte le schede della lista.

Per rifare le valutazioni e le fasi 3 e 4 dai file già nella repo, **senza** Kaggle, dump, Java e modello:

```
python 1_estrazione/valuta_estrazione.py
python 2_allineamento/valuta_allineamento.py
python 3_record_linkage/blocking.py
python 3_record_linkage/valuta_linkage.py
python 3_record_linkage/valuta_gemini.py
python 3_record_linkage/integra.py
python 4_arricchimento/arricchisci.py
python 4_arricchimento/valuta_arricchimento.py
python -m pytest 1_estrazione 2_allineamento 3_record_linkage/test_linkage.py 4_arricchimento verifica
```

Le risposte del modello sono già registrate in `dati/llm/chiamate.jsonl`. Se cambiano le etichette o i dati, può servire Ollama per le domande nuove ([istruzioni](2_allineamento/README.md#rifare-le-chiamate-al-modello)).

## Docker

Non serve: per rieseguire basta Python. Java si usa solo per rifare la ricerca nel dump ([istruzioni](4_arricchimento/README.md#il-motore-jts)).

## Dati

Le pagine HTML (`dati/html/`) e i dataset esterni (`dati/esterni/`) restano in locale e non vanno nella repo. Ogni riga estratta conserva l'URL della scheda di provenienza.
