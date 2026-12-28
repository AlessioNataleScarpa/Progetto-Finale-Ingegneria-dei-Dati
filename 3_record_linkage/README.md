# Fase 3: Record Linkage (Blocking, Regole, ComEM System One & Gemma 4 31B)

Implementazione della Fase 3 (Slide 6 & Slide 8) per il dominio **Film**.

- **Legge:** `dati/2_allineati/allineati_*.csv` (schema mediato a 16 colonne)
- **Scrive:** `coppie.csv`, `entita.csv` e `integrata.csv` in `dati/3_integrati/` (nessuna data fusion: una colonna `<colonna>__<sorgente>` per sorgente)
- **Annotazione manuale:** `dati/annotazioni/ann_coppie.csv` (lasciato da compilare a mano) + `ann_coppie_contesto.csv`

## Setup Ambiente (`uv`)

```powershell
cd "progetto finale/3_record_linkage"
uv sync
```

## Modelli Supportati (LangChain Unified Layer)

- **Baseline non-LLM:** `regole` (`RuleBasedMatcher` con `rapidfuzz`, guardia anti-remake, rinormalizzazione dinamica dei pesi).
- **Modelli System One (`langchain_core.decisions.BaseDecisionModel`, 0 output token):**
  - `clef-flash` (`Cloudflare/clef-flash` quantizzato `Q4_K_M` GGUF in `.models/clef-flash/`, escluso da Git, servito localmente via Ollama su `/v1/systemone`).
  - `gemini-decision-2` (Google AI Studio Decisions API via `GoogleGenAIClassifier`).
- **LLM Generativo ComEM:** `gemma-4-31b-it` (Google AI Studio API via `ChatGoogleGenerativeAI`).

### Inizializzazione locale `Cloudflare/clef-flash`

```powershell
uv run python scripts/setup_clef_flash.py
```

Lo script verifica Ollama, avvia il daemon se spento, scarica il file GGUF `Q4_K_M` in `.models/clef-flash/` (ignorato da Git), genera il `Modelfile`, registra `clef-flash-local` su Ollama e verifica `/v1/systemone`.

### Chiave API Google AI Studio

Crea un file `.env` (escluso da Git) in `3_record_linkage/` con:

```text
GEMINI_API_KEY=<la-tua-chiave-ai-studio>
```

## Framework ComEM (`vendor/ComEM`)

La repository open-source [`tshu-w/ComEM`](https://github.com/tshu-w/ComEM) (COLING 2025) e' clonata in `vendor/ComEM/` come riferimento e adattata/migliorata in `record_linkage/matching/comem/`:

- **Matching** (`Noul` calibrato)
- **Comparing** (`Choice` A/B con swap d'ordine e sorting `bubble`/`all`/`knockout`)
- **Selecting 1-a-1** (`Choice` su `{0..k}`)
- **Selecting 1-a-N (`*_multi`)**: supera il vincolo rigido 1-a-1 valutando $k$ domande `Noul` parallele sullo stesso stato condiviso `[anchor + top-k candidati]` in **un solo forward pass**!

Preset disponibili per `--metodo`:
`regole`, `clef_matching_only`, `clef_comem`, `gemini_selecting_only`, `comem_system_one`, `comem_system_one_multi`, `comem_gemma_4_31b`, `comem_gemma_4_31b_multi`.

## Comandi Principali

### 1. Test automatici (100% offline)

```powershell
uv run pytest -q --tb=short
```

### 2. Esecuzione pipeline (`esegui_linkage.py`)

```powershell
# Baseline non-LLM
uv run python esegui_linkage.py --blocking token_trigram_topk --metodo regole

# ComEM System One (clef-flash -> gemini-decision-2)
uv run python esegui_linkage.py --blocking token_trigram_topk --metodo comem_system_one

# ComEM System One 1-a-N (supera vincolo 1-a-1)
uv run python esegui_linkage.py --blocking token_trigram_topk --metodo comem_system_one_multi --relaxed-clustering

# ComEM Generativo (clef-flash -> Gemma 4 31B via Google AI Studio)
uv run python esegui_linkage.py --blocking token_trigram_topk --metodo comem_gemma_4_31b
```

*(Nota: finche' `dati/2_allineati/` e' vuota, puoi generare fixture di prova isolate in `.cache/dev_allineati` con `uv run python dev_bootstrap_allineati.py` e passarle con `--aligned-dir .cache/dev_allineati --output-dir .cache/dev_output`.)*

### 3. Generazione campione per annotazione manuale

```powershell
uv run python genera_campione_annotazione.py --total 220 --hard-target 80 --positive-target 80
```

Compila manualmente la colonna `match` (`1` o `0`) e `annotatore` in `dati/annotazioni/ann_coppie.csv` aiutandoti con `ann_coppie_contesto.csv`.

### 4. Valutazione (Blocking PC/RR, Matching P/R/F1, Ablazioni & Costi Slide 8)

```powershell
uv run python valuta.py --coppie-csv ../dati/3_integrati/coppie.csv
```
