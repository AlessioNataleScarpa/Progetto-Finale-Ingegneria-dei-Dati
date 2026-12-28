# Progetto finale di Ingegneria dei Dati: Film

Una tabella integrata di film costruita da un dataset pubblico e due siti web, poi arricchita con le tabelle di Wikipedia.

## Pipeline

```text
ComingSoon  ──┐
Movieplayer ──┴─► 1_estrazione ─► dati/1_estratti ──┐
CSV Kaggle  ─────────────────────► dati/esterni ────┤
                                                    ▼
                          2_allineamento (HW1) ─► dati/2_allineati
                                                    ▼
                       3_record_linkage (HW2) ─► dati/3_integrati
                                                    ▼
Dump Wikipedia ─────────► 4_arricchimento (HW5) ─► dati/4_finali
```

| Cartella | Cosa fa | Stato |
|---|---|---|
| [1_estrazione](1_estrazione) | wrapper XPath: dalle pagine web ai CSV | **fatta**: 1026 film da ComingSoon, 570 da Movieplayer; manca la valutazione |
| [2_allineamento](2_allineamento) | stesse colonne per tutte le sorgenti | da fare |
| [3_record_linkage](3_record_linkage) | stesso film = stessa riga | da fare |
| [4_arricchimento](4_arricchimento) | ricerca in Wikipedia e join | motore HW5 importato in `jts/`, il resto da fare |

**Chi fa cosa:** [docs/COMPITI.md](docs/COMPITI.md). **Fonti e licenze:** [docs/FONTI.md](docs/FONTI.md).

Le fasi **si parlano solo tramite i CSV in `dati/`**: ognuna legge la cartella della precedente e scrive nella propria. Il formato dei file è in [docs/PROPOSTA_COLONNE_E_CSV.md](docs/PROPOSTA_COLONNE_E_CSV.md) (bozza da approvare).

## Avvio

Serve Python 3.11 o successivo. I CSV della fase 1 sono già nella repo: per usarli **non** serve riscaricare le pagine. I comandi qui sotto provano il wrapper su 25 schede per sito e **sovrascrivono** quei CSV.

```
pip install -r requirements.txt
python 1_estrazione/scarica.py --limite 25
python 1_estrazione/estrai.py
python -m pytest 1_estrazione
```

Senza `--limite` si scaricano tutte le schede della lista.

## Docker

Per ora non serve. Conviene aggiungerlo quando la fase 4 userà davvero il motore Java dell'HW5: un `docker-compose.yml` con un servizio per fase e `dati/` come volume condiviso. Le cartelle sono già divise così.

## Dati

Le pagine HTML (`dati/html/`) e i dataset esterni (`dati/esterni/`) restano in locale e non vanno nella repo. Ogni riga estratta conserva l'URL della scheda di provenienza.
