# Fase 3: record linkage (HW2, ComEM)

**Problema:** "Spirited Away" e "La città incantata" sono lo stesso film; "Psycho" del 1960 e "Psycho" del 1998 no.

| Passo | Comando | Scrive in `dati/3_integrati/` |
|---|---|---|
| 1. Blocking | `python 3_record_linkage/blocking.py` | `candidati.csv` |
| 2. Valutazione | `python 3_record_linkage/valuta_linkage.py` | `valutazione_blocking.csv`, `valutazione_matching.csv` |
| 3. Tabella unica | `python 3_record_linkage/integra.py` | `coppie.csv`, `entita.csv`, `integrata.csv` |

## 1. Blocking: quali coppie confrontare

Le coppie possibili sono 64 milioni. Due strategie ne tengono poche:

| Strategia | Idea | Coppie | Pair completeness | Reduction ratio |
|---|---|---|---|---|
| `anno_regia` | stesso cognome di chi dirige, anno ±1 | 3.667 | 0,981 | 0,99994 |
| `titolo` | i 10 titoli più simili (gruppi di 3 lettere) | 26.201 | 0,944 | 0,99959 |
| **unione** | | 28.120 | 1,000 | 0,99956 |

Sbagliano in casi diversi: `titolo` non può collegare un titolo italiano a uno giapponese, `anno_regia` non può usare le schede senza regia. Per questo si usa l'unione.

La pair completeness è misurata sui 108 match annotati. Il campione viene dai due blocking più un terzo criterio (attori in comune): un match che sfugge a tutti e tre non si vedrebbe.

## 2. Matching: sono lo stesso film?

| Metodo | Come decide | Precision | Recall | F1 | F1 difficili |
|---|---|---|---|---|---|
| regole | soglie scritte a mano | 0,981 | 0,963 | 0,972 | 0,833 |
| appreso | regressione logistica, 5 parti | 1,000 | 0,963 | 0,981 | 0,882 |
| LLM a coppia | sì o no su due schede | 0,989 | 0,852 | 0,915 | 0,857 |
| ComEM | sceglie tra i primi 4 candidati, o nessuno | 0,962 | 0,926 | 0,943 | 0,878 |
| **cascata** | regole e appreso; se discordano decide ComEM | 1,000 | 0,991 | 0,995 | 0,973 |

300 coppie annotate: 108 match e 192 non match. 180 sono difficili (19 match): titoli in un'altra lingua, remake, seguiti.

- **Scegliere batte rispondere sì o no** (0,943 contro 0,915), come nel paper: vedendo più candidati insieme il modello capisce meglio qual è quello giusto.
- **Il modello locale da solo è peggiore delle regole:** è piccolo (4 miliardi di parametri) e scarta film uguali quando la durata cambia.
- **La cascata lo usa dove serve:** regole e metodo appreso concordano su quasi tutto. Restano **27 coppie contese**: il modello ne conferma 17.

**Differenza da ComEM:** nel paper anche il primo ordinamento lo fa un LLM; qui lo fa un punteggio calcolato, gratuito.

**Limiti da dichiarare**

- Le etichette sono state proposte da un LLM (Claude) e **vanno ancora verificate da una persona**: [istruzioni](../dati/annotazioni/README.md).
- La cascata è stata pensata **dopo** aver guardato i disaccordi tra i metodi, e non c'è un secondo campione di controllo: il suo F1 è ottimista.
- I match difficili sono solo 19: un errore sposta la recall di 0,05.
- Il campione contiene apposta molti casi difficili: i numeri non sono una stima su una coppia presa a caso.

**Costo:** `qwen3.5:4b` in locale, circa 590 chiamate da 1,2 secondi, 0 euro. Prompt e risposte sono in `dati/llm/chiamate.jsonl`.

## 3. Tabella unica

Regola: **al massimo un record per sorgente** in ogni film.

`integrata.csv` ha 40.165 film: 350 in tre sorgenti, 639 in due, gli altri in una sola (quasi tutti solo in Kaggle). Ogni colonna è divisa per sorgente (`durata_min__comingsoon`, `durata_min__kaggle`): nessuna fusione, e la provenienza è nel nome.

**Dopo la verifica delle etichette** si rilanciano i passi 2 e 3: il metodo appreso si allena su quelle.
