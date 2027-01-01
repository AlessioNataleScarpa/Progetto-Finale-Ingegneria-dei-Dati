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

- Le etichette sono state proposte da un LLM (Claude) e poi controllate a mano, quasi tutte da una persona sola: [dettagli](../dati/annotazioni/README.md).
- La cascata è stata pensata **dopo** aver guardato i disaccordi tra i metodi, e non c'è un secondo campione di controllo: il suo F1 è ottimista.
- I match difficili sono solo 19: un errore sposta la recall di 0,05.
- Il campione contiene apposta molti casi difficili: i numeri non sono una stima su una coppia presa a caso.

**Costo:** `qwen3.5:4b` in locale, circa 590 chiamate da 1,2 secondi, 0 euro. Prompt e risposte sono in `dati/llm/chiamate.jsonl`.

## 3. Tabella unica

Regola: **al massimo un record per sorgente** in ogni film.

`integrata.csv` ha 40.165 film: 350 in tre sorgenti, 639 in due, gli altri in una sola (quasi tutti solo in Kaggle). Ogni colonna è divisa per sorgente (`durata_min__comingsoon`, `durata_min__kaggle`): nessuna fusione, e la provenienza è nel nome.

**Se cambiano le etichette** si rilanciano i passi 2 e 3: il metodo appreso si allena su quelle.

## Implementazione alternativa (`record_linkage/`)

Un secondo record linkage, scritto da Alessio Scarpa, con altri modelli. **La tabella integrata e la fase 4 usano la versione descritta sopra**, non questa; la relazione lo riporta come secondo esperimento.

**Risultati di `gemini-decision-2`** sulle stesse 300 coppie, con i primi 4 candidati del nostro blocking (`python 3_record_linkage/valuta_gemini.py`, senza rete né chiave):

| Che cosa vede e quanti ne sceglie | Precision | Recall | F1 | F1 difficili |
|---|---|---|---|---|
| una sorgente alla volta, un solo film | 1,000 | 1,000 | 1,000 | 1,000 |
| sorgenti insieme, un solo film | 1,000 | 0,824 | 0,904 | 0,914 |
| sorgenti insieme, più film | 1,000 | 1,000 | 1,000 | 1,000 |

- **Perché la riga centrale perde match:** *Il Gladiatore* è sia su Movieplayer (0,559) sia su Kaggle (0,438), ma il modello può sceglierne uno solo. Vale per i preset `gemini_selecting_only` e `comem_system_one`; il preset `_multi` risolve.
- **1,000 non vuol dire perfetto:** le coppie sono solo 300, e le etichette, anche se controllate a mano, sono nate dalle proposte di un altro LLM.
- **Costo:** 804 chiamate, 583.721 token in ingresso, 0 euro con la chiave gratuita (50.000 token al minuto). Le risposte sono in `dati/llm/gemini_linkage.jsonl`.
- **Non misurati:** `clef-flash` (non scaricato) e `gemma-4-31b-it` (servizio non disponibile a ogni tentativo).

> **Attenzione:** senza opzioni, `esegui_linkage.py` sovrascrive `coppie.csv`, `entita.csv` e `integrata.csv` in `dati/3_integrati/`, e `genera_campione_annotazione.py` sovrascrive `dati/annotazioni/ann_coppie.csv`. I comandi qui sotto scrivono invece in `.cache/`, che Git ignora. `valuta.py` legge solo i `coppie.csv` prodotti da `esegui_linkage.py` e solo le righe con la colonna `match` compilata.

Implementazione della Fase 3 (Slide 6 & Slide 8) per il dominio **Film**.

- **Legge:** `dati/2_allineati/allineati_*.csv` (schema mediato a 16 colonne)
- **Scrive:** `coppie.csv`, `entita.csv` e `integrata.csv` in `dati/3_integrati/` (nessuna data fusion: una colonna `<colonna>__<sorgente>` per sorgente)
- **Annotazione manuale:** `dati/annotazioni/ann_coppie.csv` (lasciato da compilare a mano) + `ann_coppie_contesto.csv`

### Setup Ambiente (`uv`)

```powershell
cd 3_record_linkage
uv sync
```

### Modelli Supportati (LangChain Unified Layer)

- **Baseline non-LLM:** `regole` (`RuleBasedMatcher` con `rapidfuzz`, guardia anti-remake, rinormalizzazione dinamica dei pesi).
- **Modelli System One (`langchain_core.decisions.BaseDecisionModel`, 0 output token):**
  - `clef-flash` (`Cloudflare/clef-flash` quantizzato `Q4_K_M` GGUF in `.models/clef-flash/`, escluso da Git, servito localmente via Ollama su `/v1/systemone`).
  - `gemini-decision-2` (Google AI Studio Decisions API via `GoogleGenAIClassifier`).
- **LLM Generativo ComEM:** `gemma-4-31b-it` (Google AI Studio API via `ChatGoogleGenerativeAI`).

#### Inizializzazione locale `Cloudflare/clef-flash`

```powershell
uv run python scripts/setup_clef_flash.py
```

Lo script verifica Ollama, avvia il daemon se spento, scarica il file GGUF `Q4_K_M` in `.models/clef-flash/` (ignorato da Git), genera il `Modelfile`, registra `clef-flash-local` su Ollama e verifica `/v1/systemone`.

#### Chiave API Google AI Studio

Crea un file `.env` (escluso da Git) in `3_record_linkage/` con:

```text
GEMINI_API_KEY=<la-tua-chiave-ai-studio>
```

### Framework ComEM

Il codice degli autori è [`tshu-w/ComEM`](https://github.com/tshu-w/ComEM/tree/5b43c5b820637bb3464454f179ce07d7a19dec60) (COLING 2025). Non dichiara una licenza, quindi qui c'è solo il link alla versione usata; il nostro adattamento è in `record_linkage/matching/comem/`:

- **Matching** (`Noul` calibrato)
- **Comparing** (`Choice` A/B con swap d'ordine e sorting `bubble`/`all`/`knockout`)
- **Selecting 1-a-1** (`Choice` su `{0..k}`)
- **Selecting 1-a-N (`*_multi`)**: supera il vincolo rigido 1-a-1 valutando $k$ domande `Noul` parallele sullo stesso stato condiviso `[anchor + top-k candidati]` in **un solo forward pass**!

Preset disponibili per `--metodo`:
`regole`, `clef_matching_only`, `clef_comem`, `gemini_selecting_only`, `comem_system_one`, `comem_system_one_multi`, `comem_gemma_4_31b`, `comem_gemma_4_31b_multi`.

### Comandi Principali

#### 1. Test automatici (100% offline)

```powershell
uv run pytest -q --tb=short
```

#### 2. Esecuzione pipeline (`esegui_linkage.py`)

```powershell
# Baseline non-LLM
uv run python esegui_linkage.py --blocking token_trigram_topk --metodo regole --output-dir .cache/output

# ComEM System One (clef-flash -> gemini-decision-2)
uv run python esegui_linkage.py --blocking token_trigram_topk --metodo comem_system_one --output-dir .cache/output

# ComEM System One 1-a-N (supera vincolo 1-a-1)
uv run python esegui_linkage.py --blocking token_trigram_topk --metodo comem_system_one_multi --relaxed-clustering --output-dir .cache/output

# ComEM Generativo (clef-flash -> Gemma 4 31B via Google AI Studio)
uv run python esegui_linkage.py --blocking token_trigram_topk --metodo comem_gemma_4_31b --output-dir .cache/output
```

*(Nota: finche' `dati/2_allineati/` e' vuota, puoi generare fixture di prova isolate in `.cache/dev_allineati` con `uv run python dev_bootstrap_allineati.py` e passarle con `--aligned-dir .cache/dev_allineati --output-dir .cache/dev_output`.)*

#### 3. Generazione campione per annotazione manuale

```powershell
uv run python genera_campione_annotazione.py --total 220 --hard-target 80 --positive-target 80 --output-csv .cache/ann_coppie.csv
```

Compila manualmente la colonna `match` (`1` o `0`) e `annotatore` in `.cache/ann_coppie.csv` aiutandoti con `ann_coppie_contesto.csv`.

#### 4. Valutazione (Blocking PC/RR, Matching P/R/F1, Ablazioni & Costi Slide 8)

```powershell
uv run python valuta.py --coppie-csv .cache/output/coppie.csv
```
