# Piano Tecnico e Operativo — Progetto Finale di Ingegneria dei Dati

**Corso:** Ingegneria dei Dati (Prof. Paolo Merialdo — Università degli Studi Roma Tre)  
**Stato Documento:** `v1.0 — Piano Architetturale e Metodologico (Pre-Implementazione)`  
**Cartella Target:** `progetto finale/`

---

## Indice
1. [Audit e Mappatura degli Homework (`HW1`–`HW5` ed `Esercizi`)](#1-audit-e-mappatura-degli-homework-hw1hw5-ed-esercizi)
2. [Proposta di Domini Applicativi (3 Candidati + Verifica Empirica su `HW5`)](#2-proposta-di-domini-applicativi-3-candidati--verifica-empirica-su-hw5)
3. [Ricerca e Selezione di Codice Open-Source (inclusi i Paper Esposti)](#3-ricerca-e-selezione-di-codice-open-source-inclusi-i-paper-esposti)
4. [Architettura della Cartella `progetto finale` e Modello di Provenienza](#4-architettura-della-cartella-progetto-finale-e-modello-di-provenienza)
5. [Piano Esecutivo Fase per Fase (Fasi 1–4) e Piano di Valutazione](#5-piano-esecutivo-fase-per-fase-fasi-14-e-piano-di-valutazione)
6. [Roadmap Operativa, Milestone, Checklist di Verifica e Gestione Rischi](#6-roadmap-operativa-milestone-checklist-di-verifica-e-gestione-rischi)

---

## 1. Audit e Mappatura degli Homework (`HW1`–`HW5` ed `Esercizi`)

L'ispezione completa del workspace corrente ha evidenziato un patrimonio tecnico e teorico già molto maturo, distribuito tra seminari su paper allo stato dell'arte (`HW1`, `HW2`), un laboratorio Python di Web Data Extraction (`Esercizi`) e tre sistemi Java/Maven basati su Apache Lucene (`HW3`, `HW4`, `HW5`).

### 1.1 Inventario Analitico del Workspace

| Cartella | Contenuto Rilevato | Stack Tecnologico | Rilevanza per il Progetto Finale |
| :--- | :--- | :--- | :--- |
| **`HW1/`** | Paper PDF *ReasonAlign: A Prompt-Based Framework for Zero-Shot Schema Alignment Across Data Sources* (Zhou et al., IEEE BigData 2025), `Appunti_ReasonAlign.txt`, `Analisi_Critica_ReasonAlign.pptx/.pdf`, `generate_presentation.py` (53 KB). | Python (`python-pptx`) + Teoria CSP/LLM | **Fase 2 (Schema Alignment)** + **Generazione Slide**. Specifica formale completa del motore a vincoli `R2-L` (chiusura transitiva, cardinalità, compatibilità relazionale, backtracking). |
| **`HW2/`** | Paper PDF *Match, Compare, or Select? An Investigation of Large Language Models for Entity Matching* (Wang et al., COLING 2025) e presentazione `Match, Compare, or Select_ Analisi di LLM per Entity Matching.pptx`. | Teoria Entity Matching / Framework **ComEM** | **Fase 3 (Record Linkage — Matching)**. Architettura compound a 2 stadi (ranking locale top-$k$ + LLM *Selecting* in-context $O(1)$) e analisi critica di *position bias* e vincoli 1-a-1. |
| **`Esercizi/`** | `main.py` (309 righe: wrapper XPath dichiarativo JSON, download HTTP con `curl_cffi`, backoff esponenziale + jitter, validazione DOM anti-soft-block, report copertura per attributo), `risultati_estrazione.json`, `risultati_llm_extractor(parte2).json`, `pyproject.toml`. | Python 3.12+/3.14, `curl-cffi`, `lxml`, `uv` | **Fase 1 (Estrazione Web)**. Fornisce già il motore di esecuzione XPath (`estrai_valore_xpath`) con supporto a fallback multi-ramo (`\|`) e `normalize-space()`. |
| **`HW3/`** | Motore IR dual-index (`FilenameAnalyzer`, `ContentAnalyzer` con UAX#29, `ElisionFilter`, `ASCIIFoldingFilter`, Snowball stemmer, `BenchmarkService`, `RELAZIONE.md`). | Java 21 LTS, Maven, Apache Lucene 9.12.0 | **Supporto indiretto**. Pattern di normalizzazione testuale IT/EN e struttura di benchmark; lato Lucene è superato da `HW5` (Lucene 10.3). |
| **`HW4/`** | Motore IR su dump `itwikinews` (`WikinewsIndexer` in streaming `.tar.gz` via `commons-compress`, `TextExtractor` con `jsoup`, `Evaluator` con P@10/nDCG@10/MRR, `RELAZIONE_TECNICA_HW4.md` + `pdf_style.css`). | Java 25, Maven Wrapper, Apache Lucene 10.6, Jsoup | **Valutazione IR e Template Relazione**. Riutilizzabile il foglio di stile accademico `pdf_style.css` per generare la relazione finale di ~10 pagine in PDF. |
| **`HW5/`** | Sistema completo **Joinable Table Search (`jts.jar`)**: `MergeListSearcher`, `MergeOptSearcher` (pruning esatto `tau > rem`), `LuceneQuerySearcher`, `WikiTablesJsonSource`, `CsvTableSource`, `Normalizers` (`standard`, `enhanced`), `SearchApiService` (server REST), frontend React, `build-presentation.js`, dump **`data/tables.tar.gz` (1,03 GB, 550.271 tabelle, 2.343.639 colonne)** e indici già costruiti (`index/` e `index-enhanced/`). | Java 21 LTS, Maven, Apache Lucene 10.3 (122 test, 100% coverage) | **Fase 4 (Table Search & Arricchimento Wikipedia)**. Componente **pronta in produzione**: l'indice `HW5/index-enhanced` è già compilato e risponde in **0,64 ms (mediana)** su 2,34 milioni di colonne. |

---

### 1.2 Mappatura Puntuale: Cosa Riportare, Cosa Refactorizzare, Cosa Manca

#### A. Componenti Pronte al Riuso Diretto (Zero o Minimo Adattamento)
1. **`HW5/target/jts.jar` + `HW5/index-enhanced/` + `HW5/data/tables.tar.gz`**:
   - **Come si riusa**: Non serve né re-implementare `MergeList` né ricostruire l'indice da 667 MB. `jts.jar` supporta già da CLI l'interrogazione diretta da colonne CSV (`java -jar jts.jar search --index ../HW5/index-enhanced --csv integrated.csv --col <idx> --normalizer enhanced --algo mergeopt --tie-break size --same-type`) oppure l'esposizione di API JSON in RAM tramite `jts.jar serve --index ../HW5/index-enhanced --port 8080` (`SearchApiService.search` restituisce `overlap`, `containment`, `jaccard`, `header`, `context`, `matchedTokens` e latenza al sub-millisecondo).
2. **`HW5/src/main/java/it/uniroma3/idd/jts/normalize/Normalizers.java`**:
   - **Come si riusa**: La logica di `Normalizers.enhanced()` (NFKC, rimozione note Wikipedia `[1]`, rimozione artefatti immagine `23x15px`, rimozione diacritici NFD, compattazione numeri con virgole delle migliaia `1,234` → `1234` e dizionario `NULL_MARKERS`) va replicata fedelmente in un modulo Python condiviso `src/idd_pipeline/normalizers.py` affinché i valori della nostra tabella integrata siano normalizzati esattamente con la stessa funzione dell'indice Lucene di `HW5`.
3. **`Esercizi/main.py` → funzione `estrai_valore_xpath(tree, xpath_expr)` e schema `WRAPPER_CONFIG`**:
   - **Come si riusa**: Il valutatore XPath su `lxml.html` gestisce già sia espressioni scalari `normalize-space(...)` con fallback `|` in ordine di priorità, sia nodi lista multi-valore (es. cast o generi).
4. **`HW4/data/Relazione/pdf_style.css` e `HW1/generate_presentation.py` (`HW5/presentation/build-presentation.js`)**:
   - **Come si riusano**: Automazione della generazione della Relazione (~10 pagine) e delle Slide per l'orale direttamente a partire dai CSV/JSON salvati in `metrics/`.

#### B. Componenti da Refactorizzare
1. **Separazione rigorosa tra *Crawler/Downloader* ed *Extractor* (da `Esercizi/main.py`)**:
   - *Problema attuale*: `Esercizi/main.py` scarica l'HTML in RAM, applica gli XPath al volo e scarta l'HTML (salvando solo `debug_pagina_bloccata.html` in caso di errore), senza verificare `robots.txt`.
   - *Refactoring richiesto*:
     - **`crawler.py` (Online, eseguito una sola volta)**: Verifica programmaticamente `robots.txt` (`protego` / `urllib.robotparser`), applica rate-limiting cortese (`1.5–3.0 s` + jitter) con `User-Agent` accademico trasparente, **non aggira mai CAPTCHA o blocchi anti-bot**, salva ogni pagina HTML grezza compressa in `data/raw_html/<site>/<entity_slug>.html.gz` e registra `crawl_manifest.csv` (`page_id`, `url`, `http_status`, `timestamp_utc`, `sha256`, `size_bytes`).
     - **`xpath_extractor.py` e `llm_extractor.py` (100% Offline)**: Leggono esclusivamente i file `.html.gz` locali dal dump, garantendo **riproducibilità deterministica** e confronto equo (stesso identico HTML in input a XPath e all'LLM).

#### C. Componenti Mancanti da Sviluppare ex-novo (o Integrare da Open-Source)
1. **Modulo di Telemetria e Cost-Tracking LLM (`llm_client.py`)**: Wrapper centralizzato attorno alle API LLM che versiona i prompt (con hash SHA-256) e registra in append su `metrics/llm_telemetry.jsonl` ogni singola chiamata (`phase`, `model`, `prompt_id`, `input_tokens`, `output_tokens`, `latency_ms`, `estimated_cost_usd`).
2. **Pipeline Fase 2 (Schema Alignment & Data Normalization)**: Definizione schema mediato, baseline automatica (`Valentine`: COMA / JaccardLevenshtein / DistributionBased) vs approccio LLM constraint-based (*ReasonAlign* da `HW1`), più normalizzatori tipizzati (date ISO-8601, valute/unità, durate, nomi).
3. **Pipeline Fase 3 (Blocking + Entity Matching)**: Almeno 2 strategie di blocking valutate con `Pair Completeness` e `Reduction Ratio`, seguite da almeno 2 metodi di matching (regole/ML tradizionali vs *ComEM* da `HW2`) valutati su $\ge 200$ coppie annotate a mano comprensive di *hard negatives*.
4. **Estrattore Tabellare Completo e Left-Join Provenance-Aware per Fase 4 (`wiki_joiner.py`)**: `HW5` restituisce gli ID delle colonne top-$k$ (`<tableId>#<colIdx>`), ma manca il modulo che estrae tutte le righe e colonne delle $\ge 2$ tabelle Wikipedia scelte da `tables.tar.gz` e realizza il join con la tabella integrata mantenendo la provenienza senza data fusion.
5. **Motore di Assemblaggio *No-Data-Fusion* (`integrator.py`)**: Costruzione della tabella finale in CSV che conserva tutti i valori discordanti forniti dalle diverse sorgenti per la medesima entità, tracciando puntualmente la sorgente di ciascun valore.

---

## 2. Proposta di Domini Applicativi (3 Candidati + Verifica Empirica su `HW5`)

### 2.1 Scoperta Tecnica Preliminare sul Dump Wikipedia di `HW5`
Dall'ispezione di `HW5/results/queries-full.csv` e dall'esecuzione di query di test reali su `HW5/index-enhanced`, è emerso un vincolo strutturale decisivo per la scelta del dominio:
> **Il dump `HW5/data/tables.tar.gz` (550.271 tabelle) proviene da Wikipedia in lingua INGLESE, snapshot DBpedia Ottobre 2016 (`dbpv=2016-10`).**

Questa evidenza empirica permette di scartare subito due scelte ad alto rischio:
- *Musei e luoghi della cultura (focus Italia/MiC)*: i nomi locali italiani (*"Pinacoteca Civica di..."*, *"Museo Archeologico Nazionale di..."*) avrebbero overlap quasi nullo (`|Q ∩ X| ≈ 0`) con tabelle Wikipedia in inglese.
- *Calcio (statistiche stagionali recenti)*: i principali portali calcistici (*FBref*, *Transfermarkt*, *WhoScored*) adottano protezioni Cloudflare Turnstile molto aggressive e clausole ToS restrittive; inoltre rose e statistiche 2025/2026 risulterebbero disallineate rispetto allo snapshot Wikipedia `2016-10`.

Di seguito vengono valutati i **3 migliori domini candidati**, tutti testati empiricamente sull'indice reale `HW5/index-enhanced`.

---

### 2.2 Candidato 1 (CONSIGLIATO ⭐): Film Internazionali (Classici e Film Rilevanti fino al 2016)

Focalizzando il campione su **1.000–1.500 film internazionali di rilievo distribuiti fino al 2016** (es. film con $\ge 25.000$ voti o candidati a premi principali tra il 1960 e il 2016), si ottiene una sovrapposizione altissima tra dataset pubblici, portali web cinematografici e il dump Wikipedia `2016-10`.

- **Dataset Pubblici Scaricabili (con Licenza)**:
  1. **Kaggle — *The Movies Dataset* (`rounakbanik/the-movies-dataset`)**: **Licenza `CC0 1.0 Universal (Public Domain)`**. Contiene metadati completi per ~45.000 film rilasciati fino a luglio 2017 (`title`, `original_title`, `release_date`, `runtime`, `budget`, `revenue`, `genres`, `original_language`, `production_companies`, `production_countries`, `cast`, `director` da `credits.csv`).
  2. *(Opzionale / Complementare)* **MovieLens 25M (`grouplens.org/datasets/movielens/`)**: **GroupLens Research License** (uso accademico gratuito esplicito) oppure **IMDb Non-Commercial Datasets (`datasets.imdbws.com`)** (**IMDb Non-Commercial License**).
- **Siti Web Data-Intensive ($\ge 500$ pagine entità, senza login, scraping-friendly)**:
  1. **Sito Web 1 — `MYmovies.it`** (`https://www.mymovies.it/film/<anno>/<slug>/`):
     - * Caratteristiche*: Pagine HTML Server-Side Rendered (SSR) statiche, nessun login richiesto, oltre 50.000 schede film, struttura DOM stabile.
     - *Attributi estraibili*: Titolo italiano, titolo originale, anno, regista, cast principale, durata (minuti), genere, paese di produzione, casa di distribuzione, rating *MYmonetro*.
  2. **Sito Web 2 — `ComingSoon.it`** (`https://www.comingsoon.it/film/<slug>/<id>/scheda/`) **oppure `The-Numbers.com`** (`https://www.the-numbers.com/movie/<slug>`):
     - *Caratteristiche*: Pagine scheda film SSR prive di login, navigabili tramite sitemap/indici alfabetici o per anno nel pieno rispetto di `robots.txt` e con rate-limiting cortese (`2–3 s/req`).
     - *Attributi estraibili*: Titolo, titolo originale, regia, sceneggiatura, fotografia, montaggio, musica, anno, durata, paese, incasso/box office, voto utenti/critica.
  - *(Sito di backup pre-validato)*: **AFI Catalog of Feature Films** (`catalog.afi.com`, database storico accademico dell'American Film Institute, pubblico e gratuito).
- **Copertura Reale Verificata sul Dump Wikipedia di `HW5`**:
  - Query di prova eseguita su `HW5/index-enhanced` con soli 10 titoli (`Inception`, `The Dark Knight`, `Pulp Fiction`, `The Godfather`, `Forrest Gump`, `Fight Club`, `Interstellar`, `The Matrix`, `Goodfellas`, `The Shawshank Redemption`):
    - **10/10 token trovati nel dizionario**, **333 tabelle candidate** restituite in `101 ms` (cold JVM).
    - **Join semantici reali già individuati nella Top-5**:
      - `Academy_Award_for_Best_Film_Editing` (colonna `Film`, overlap 5/10, `|X|=50`) → arricchisce con candidature/vittorie agli Oscar e montatori!
      - `List_of_British_Academy_Award_nominees_and_winners` (colonna `Film`, overlap 4/10, `|X|=48`) → arricchisce con premi BAFTA!
    - **Join puramente sintattici da scartare e discutere nella relazione (richiesta esplicita Slide 7!)**:
      - `List_of_Everything_Wrong_With..._episodes` (colonna `Title`, overlap 5/10, `|X|=353`) → episodi del canale YouTube satirico *CinemaSins* intitolati come i film, ma l'entità della riga è l'episodio web (con durata in secondi e conteggio "sins"), NON il film!
  - Permette facilmente **$\ge 5$ query distinte** su colonne diverse della tabella integrata: `original_title`, `director`, `lead_actor`, `production_company`, `country`.

---

### 2.3 Candidato 2: Grandi Imprese Quotate (S&P 500 & Global 2000)

- **Dataset Pubblici Scaricabili (con Licenza)**:
  1. **DataHub — *S&P 500 Companies with Financial Information***: **Licenza `ODC-PDDL-1.0 (Public Domain)`** + **SEC EDGAR Company Facts (`data.sec.gov`)**: **US Government Public Domain (`17 U.S.C. § 105`)** (oltre 5.000 aziende quotate con `cik`, `ticker`, `legal_name`, `sic_industry`, `state_of_incorporation`, `revenue`, `assets`, `employees`).
  2. **Kaggle — *Forbes Global 2000 (pre-2017 / historical)***: **Licenza `CC0: Public Domain`**.
- **Siti Web Data-Intensive ($\ge 500$ pagine entità, senza login)**:
  1. **Sito Web 1 — `WikiRate.org`** (`https://wikirate.org/<Company_Name>`): Portale open-data corporate/ESG con licenza esplicita **`CC BY 4.0`**, oltre 10.000 pagine profilo aziendali senza login (fatturato, dipendenti, sede, emissioni, certificazioni).
  2. **Sito Web 2 — `CompaniesMarketCap.com`** (`https://companiesmarketcap.com/<slug>/marketcap/`) oppure **`B-Corp Global Directory`** (`https://www.bcorporation.net/en-us/find-a-b-corp/company/<slug>/`): Pagine profilo pubbliche (>5.000 entità) con market cap, revenue, settore, paese, anno di fondazione, dipendenti (previa verifica `robots.txt` su singole route).
- **Copertura Reale Verificata sul Dump Wikipedia di `HW5`**:
  - Query di prova su 10 aziende (`Apple Inc.`, `Microsoft`, `Alphabet Inc.`, `Amazon.com`, `ExxonMobil`, `Berkshire Hathaway`, `JPMorgan Chase`, `Johnson & Johnson`, `Walmart`, `General Electric`):
    - **9/10 token trovati**, **153 tabelle candidate**.
    - **Join semantici reali nella Top-3**: `Dow_Jones_Industrial_Average` (`Company`), `List_of_largest_companies_by_revenue` (`Name`), `List_of_S&P_500_companies` (`Security`, 504 righe con GICS Sector, Sub-Industry, Headquarters, Date First Added).
    - **Join sintattico spurio nella Top-5**: `The_World's_Billionaires` (`Source(s) of wealth`) → match sintattico sul nome dell'azienda, ma la chiave primaria della tabella Wikipedia è il miliardario (`Bill Gates`, `Jeff Bezos`, `Warren Buffett`), non l'impresa!

---

### 2.4 Candidato 3: Università e Istituti di Ricerca Mondiali

- **Dataset Pubblici Scaricabili (con Licenza)**:
  1. **ROR (Research Organization Registry) Data Dump (`zenodo.org`, comunità ROR)**: **Licenza `CC0 1.0 Public Domain`**. Oltre 100.000 università ed enti di ricerca mondiali con `name`, `aliases`, `acronyms`, `established_year`, `city`, `country`, `wikipedia_url`, `types`.
  2. **Kaggle — *World University Rankings (CWUR / ARWU / THE)***: **Licenza `CC0: Public Domain`** (punteggi di ricerca, citazioni, alumni premi Nobel, ranking mondiale/nazionale).
- **Siti Web Data-Intensive ($\ge 500$ pagine entità, senza login)**:
  1. **Sito Web 1 — `EduRank.org`** (`https://edurank.org/uni/<slug>/`): Oltre 14.000 schede ateneo statiche SSR senza login (`founded`, `enrollment`, `acceptance_rate`, `funding_type`, `global_rank`, `country_rank`, `publications`, `citations`).
  2. **Sito Web 2 — `uniRank / 4icu.org`** (`https://www.unirank.org/...`) oppure **`SCImago Institutions Rankings`** (`https://www.scimagoir.com/institution.php?idp=...`): Migliaia di pagine profilo istituzionali con fascia iscritti, motto, anno fondazione, città, settore disciplinare.
- **Copertura Reale Verificata sul Dump Wikipedia di `HW5`**:
  - Query di prova su 8 atenei (`Harvard University`, `Stanford University`, `MIT`, `University of Oxford`, `University of Cambridge`, `ETH Zurich`, `Sapienza University of Rome`, `University of Bologna`):
    - **8/8 token trovati**, **188 tabelle candidate**.
    - **Join semantici e casi critici**: `List_of_oldest_universities_in_continuous_operation` (join 1:1 sull'ateneo) vs `Nobel_Prize_laureates_by_secondary_school_affiliation` (overlap 7/8, ma granularità 1:N sui singoli vincitori del Nobel).

---

### 2.5 Matrice Comparativa e Motivazione della Scelta Principale (`Film`)

| Criterio di Valutazione | **1. Film (CONSIGLIATO ⭐)** | **2. Grandi Imprese** | **3. Università** |
| :--- | :---: | :---: | :---: |
| **Licenza Open Data chiara (`CC0`)** | Eccellente (Kaggle Movies `CC0`) | Ottima (SEC EDGAR `Public Domain`) | Eccellente (ROR `CC0`) |
| **Facilità Scraping SSR & `robots.txt`** | **Alta** (`MYmovies` + `ComingSoon` / `AFI`) | Media (molti siti finanziari hanno ToS restrittive) | Alta (`EduRank` + `uniRank`) |
| **Ricchezza Eterogeneità Schema (Fase 2)** | **Massima** (attributi IT vs EN, unità durata/valuta, ruoli crew) | Alta (metriche contabili/fiscali) | Media (pochi attributi numerici standard) |
| **Qualità "Coppie Difficili" (Fase 3)** | **Massima** (remake omonimi *1995 vs 2017*, sequel, titoli tradotti IT/EN, registi omonimi) | Alta (holding vs sussidiarie, Class A vs Class C) | Alta (*Univ. of Washington* vs *Washington Univ. in St. Louis*) |
| **Valore del Vincolo "No Data Fusion"** | **Massimo** (durate theatrical vs cut, date uscita USA vs IT, voti/incassi diversi per fonte) | Alto (fatturati di anni fiscali diversi) | Medio (stime studenti per fasce) |
| **Overlap con Wikipedia `HW5` (`2016-10`)** | **Altissimo** (Oscar, BAFTA, Box Office, festival + ottimi falsi positivi sintattici) | Alto (S&P 500, Dow Jones, Fortune) | Alto (ranking storici, fondazione, Nobel) |

> **Raccomandazione Principale**: Scegliere **Film Internazionali (1960–2016)** combinando **Kaggle Movies Dataset (`CC0`, EN)** + **`MYmovies.it` (IT)** + **`ComingSoon.it` (IT)** (o `AFI Catalog` / `The Numbers` in EN). L'incrocio tra una sorgente anglofona (`CC0`) e due portali italiani SSR crea un banco di prova **scientificamente ideale** sia per lo Schema Alignment cross-linguale (*ReasonAlign*), sia per l'Entity Matching su titoli tradotti e remake omonimi (*ComEM* vs edit-distance), sia per l'arricchimento su Wikipedia inglese (`HW5`) tramite la colonna `original_title` e `director`!

---

## 3. Ricerca e Selezione di Codice Open-Source (inclusi i Paper Esposti)

In conformità con le regole del corso, combiniamo il nostro codice (`Esercizi` + `HW5`) con librerie open-source consolidate e con i due framework scientifici presentati dal gruppo durante il semestre (*ReasonAlign* in `HW1` e *ComEM* in `HW2`).

### 3.1 Fase 1 — Web Crawling & Data Extraction

| Strumento / Repo | Ruolo nella Fase 1 | Pro | Contro | Sforzo Integrazione |
| :--- | :--- | :--- | :--- | :---: |
| **`protego`** (`scrapy/protego`, BSD-3) + **`curl_cffi`** + **`lxml`** *(da `Esercizi/main.py`)* | Crawler cortese (`robots.txt`-compliant) + **Metodo Tradizionale (Wrapper XPath)** | Già padroneggiato in `Esercizi`; velocissimo (`<2 ms/pagina` offline), costo API \$0, deterministico. | Richiede scrittura manuale degli XPath per ciascuno dei 2 siti; sensibile a variazioni di template DOM. | **Basso** (refactoring di `Esercizi/main.py`) |
| **`lxml.html.clean`** + **OpenAI / Gemini SDK (`Structured Outputs` via `pydantic`)** | **Metodo LLM (Zero/Few-Shot Structured Extraction)** | Estrae JSON tipizzato conforme allo schema Pydantic senza scrivere XPath; gestisce campi semi-strutturati (es. *"Regia di X, con Y, Z — Francia 2011, 112 min"*). | Costo in token se si invia HTML sporco; latenza ~0.8–2.0 s/chiamata. *Mitigazione*: pruning DOM (`<script>`, `<style>`, `<svg>`, footer/nav) riduce i token HTML dell'85%. | **Basso** |

### 3.2 Fase 2 — Schema Alignment

| Strumento / Repo | Ruolo nella Fase 2 | Pro | Contro | Sforzo Integrazione |
| :--- | :--- | :--- | :--- | :---: |
| **`Valentine`** (`delftdata/valentine`, Apache-2.0, TU Delft — ICDE 2021) | **Baseline Tradizionale Open-Source** (*COMA*, *Cupid*, *Similarity Flooding*, *JaccardDistance*, *DistributionBased*) | Implementa in Python su DataFrame Pandas esattamente le baseline classiche citate nel paper *ReasonAlign* (`COMA`, `Cupid`); include calcolo nativo di Precision/Recall/F1. | COMA in Valentine usa un wrapper Java interno; i matcher puramente lessicali soffrono sugli attributi cross-linguali IT↔EN (`durata_min` ↔ `runtime`). | **Basso** (`pip install valentine`) |
| **Replica Fedele di *ReasonAlign* (`R2-L` CSP Engine)** *(da `HW1`, Zhou et al. IEEE BigData 2025)* | **Metodo Avanzato LLM + Ragionamento Simbolico a Vincoli Globali** | *Nota da ricerca web*: gli autori di *ReasonAlign* non hanno ancora rilasciato un repo pubblico ufficiale, ma abbiamo il PDF e l'analisi completa in `HW1`. Implementare in Python (~250 righe) l'estrazione segnali semantici LLM + `sentence-transformers` ($E$) e il solver CSP deterministico `R2-L` (chiusura di equivalenza, cardinalità 1:1, compatibilità di tipo/unità, bounded backtracking + canonical naming) valorizza enormemente `HW1` all'orale! | Su soli 3–4 schemi con ~12–15 attributi ciascuno lo spazio CSP è piccolo (converge in <5 ms), quindi va documentato onestamente che il guadagno principale è l'eliminazione delle collisioni semantiche (es. `title_it` vs `original_title`, `budget` vs `box_office`). | **Medio** (~1 giorno di sviluppo pulito e testato) |
| *(Alternativa Open-Source)* **`Magneto`** (`VIDA-NYU/magneto-matcher`, MIT — paper in lista `HW3`) | Alternativa SLM + LLM Reranker pronta all'uso | Repository ufficiale Python mantenuto dalla NYU (retrieval con Small LM + reranking con LLM). | Non impone i vincoli globali CSP di *ReasonAlign* esposto dal nostro gruppo in `HW1`. | **Basso-Medio** |

### 3.3 Fase 3 — Record Linkage (Blocking + Entity Matching)

| Strumento / Repo | Ruolo nella Fase 3 | Pro | Contro | Sforzo Integrazione |
| :--- | :--- | :--- | :--- | :---: |
| **`recordlinkage`** (`J535D165/recordlinkage`, BSD-3) + **`rapidfuzz`** | **Blocking Tradizionale (B1/B2)** + **Matching Rule-Based / Supervisionato Classico (M1)** | API Python standard su MultiIndex Pandas (`Block`, `SortedNeighbourhood`), metriche Jaro-Winkler/Levenshtein in C++ ultra-rapide (`rapidfuzz`), classificatori ECM/Fellegi-Sunter e Logistic/RandomForest. | Il blocking lessicale puro sul titolo fallisce quando il titolo italiano differisce radicalmente dall'originale inglese. | **Basso** |
| **`pyJedAI`** (`AI-team-UoA/pyJedAI`, Apache-2.0) o **`sentence-transformers` + `FAISS`** | **Blocking Semantico / Token Meta-Blocking (B2/B3)** | Calcola nativamente `Pair Completeness` e `Reduction Ratio`; il blocking vettoriale top-$K$ su stringa composita `(anno + regista + titolo)` cattura anche match cross-linguali! | Richiede embedding model leggero locale (es. `paraphrase-multilingual-MiniLM-L12-v2`, gira su CPU in <10 secondi su 3.000 record). | **Basso** |
| **`ComEM`** (`tshu-w/ComEM`, repo ufficiale COLING 2025 — *Wang et al.*, esposto in `HW2`) | **Metodo Avanzato LLM Compound Entity Matching (M2)** | Repo Python ufficiale del paper presentato in `HW2`! Combina **Fase 1 (Ranking/Filtering locale top-$k$, $k=4$)** con **Fase 2 (LLM In-Context *Selecting* $O(1)$ chiamata per record ancora)**. Abbatte i costi API di $4\times\text{–}10\times$ rispetto al pairwise LLM matching e risolve la coerenza contestuale 1-a-1! | Il repo originale usa `Flan-T5-XL` su GPU per il ranking di Fase 1. *Adattamento smart*: possiamo usare un Cross-Encoder leggero CPU-friendly (o `Flan-T5-base` / scorer M1) come ranker top-4, oppure testare fedelmente *Pairwise Matching* vs *In-Context Selecting* tramite il nostro `llm_client.py`! | **Medio** (adattamento loader CSV + integrazione con `llm_telemetry.jsonl`) |
| *(Opzionale)* **`Ditto` (`MarcoNapoleone/FAIR-DA4ER`)** o **`Dedupe`** | Baseline PLM / Active Learning citata nei corsi precedenti del docente | Riferimento classico della letteratura ER. | `FAIR-DA4ER` richiede PyTorch/Transformers legacy e training set più ampio; superfluo se confrontiamo già `Rule-Based` + `ML Classico (RandomForest su feature di similarità)` + `ComEM (LLM)`. | **Medio-Alto** (consigliato solo come terzo confronto opzionale) |

### 3.4 Fase 4 — Joinable Table Search & Arricchimento Wikipedia

| Strumento / Repo | Ruolo nella Fase 4 | Pro | Contro | Sforzo Integrazione |
| :--- | :--- | :--- | :--- | :---: |
| **`HW5` — `JoinableTableSearch` (`jts.jar`)** (nostro codice Java 21 + Lucene 10.3) | **Motore Core `MergeList` & `MergeOpt`** sull'indice `HW5/index-enhanced` | Già sviluppato, testato al 100% e indicizzato sulle 550.271 tabelle! Latenza ~1 ms, supporta `--normalizer enhanced`, `--tie-break size` e `--same-type`. | Restituisce i metadati delle colonne top-$k$, non l'intero CSV della tabella Wikipedia pronta per il join. | **Nullo per la ricerca** + **Basso** per script Python di estrazione tabella da `tables.tar.gz` |
| **Modulo *LLM Semantic Table Reranker*** *(ispirato alla lezione del 04/12/2026)* | **Confronto Facoltativo LLM in Fase 4** (Slide 7) | Dato l'output top-20 di `MergeOpt` (header, `referenceContext` URL DBpedia, sample valori, overlap, containment), un singolo prompt LLM classifica ogni tabella candidata in `SEMANTIC_1_TO_1_JOIN`, `ONE_TO_MANY_AGGREGATION`, o `SYNTACTIC_FALSE_POSITIVE`, ricalcolando `P@10`! | Costo irrisorio: 5 query $\times$ 1 chiamata LLM = **5 chiamate API totali (< \$0.01)** per un confronto sperimentale di altissimo valore nella relazione! | **Basso** |

---

## 4. Architettura della Cartella `progetto finale` e Modello di Provenienza

### 4.1 Nota Ingegneristica sul Nome Cartella (`progetto finale` vs `progetto_finale`)
- **Scelta adottata**: Manteniamo la cartella radice chiamata **`progetto finale`** come richiesto, garantendo **compatibilità 100% con Python, Git, PowerShell e Java/Maven** grazie a tre regole architetturali:
  1. Il package Python interno risiede in `src/idd_pipeline/` (identificatore PEP-8 valido senza spazi: `import idd_pipeline`).
  2. Tutti gli script usano `pathlib.Path(__file__).resolve().parents[...]` (mai concatenazioni di stringhe shell non quotate).
  3. Quando `progetto finale/` diventa la root della repository Git pubblica (`git init` dentro `progetto finale/`), tutti i percorsi interni al repository sono relativi (`data/...`, `src/...`, `metrics/...`) e quindi totalmente indipendenti dal nome della directory padre!

### 4.2 Struttura ad Albero Completa di `progetto finale/`

```text
progetto finale/
├── README.md                              # Guida completa step-by-step per rieseguire Fasi 1-4 e rigenerare metriche/grafici
├── LICENSE                                # Licenza del codice (es. MIT) + rimando a data/external/SOURCES_LICENSES.md
├── pyproject.toml                         # Dipendenze Python bloccate (uv / pip) per riproducibilità esatta
├── .env.example                           # Template chiavi API (OPENAI_API_KEY / GEMINI_API_KEY, JTS_INDEX_PATH, ecc.)
├── .gitignore                             # Ignora .env, .venv, file >100MB (tables.tar.gz e indice Lucene restano esterni/scaricabili)
├── run_all.ps1                            # Script one-click Windows PowerShell per rieseguire l'intera pipeline offline
├── run_all.sh                             # Script one-click Linux/macOS per il docente
│
├── configs/
│   ├── project_config.yaml                # Parametri globali: seed=42, percorsi HW5, modelli LLM, soglie
│   ├── mediated_schema.yaml               # Definizione formale dello Schema Mediato (tipi, unità, vincoli ReasonAlign)
│   ├── wrappers/
│   │   ├── site1_xpath.json               # Regole XPath per Sito Web 1 (formato evoluto da Esercizi/main.py)
│   │   └── site2_xpath.json               # Regole XPath per Sito Web 2
│   └── prompts/                           # TUTTI i prompt LLM versionati e referenziati tramite ID + SHA-256
│       ├── phase1_html_extraction_v1.yaml
│       ├── phase2_reasonalign_signals_v1.yaml
│       ├── phase2_reasonalign_naming_v1.yaml
│       ├── phase3_comem_matching_v1.yaml
│       ├── phase3_comem_selecting_v1.yaml
│       ├── phase4_table_joinability_v1.yaml
│       └── annotation_assistant_v1.yaml
│
├── data/
│   ├── external/
│   │   ├── SOURCES_LICENSES.md            # URL ufficiali, data accesso, hash SHA-256 e licenze (CC0, ecc.) dei dataset pubblici
│   │   └── download_sources.py            # Scarica i CSV pubblici e verifica/scarica tables.tar.gz di HW5
│   │
│   ├── raw_html/                          # Dump locale conservato delle pagine scaricate (>=500 per sito)
│   │   ├── crawl_manifest.csv             # page_id, site, url, robots_allowed, http_status, fetched_at, sha256, bytes
│   │   ├── robots_txt_snapshots/          # Copia datata dei file robots.txt dei 2 siti al momento del crawl
│   │   ├── site1/                         # ~550 file <page_id>.html.gz (~12-15 MB totali compressi -> compatibile Git!)
│   │   └── site2/                         # ~550 file <page_id>.html.gz (~12-15 MB totali compressi -> compatibile Git!)
│   │
│   ├── annotations/                       # TUTTE LE GROUND TRUTH VERIFICATE A MANO (in CSV, tracciate in Git)
│   │   ├── ANNOTATION_PROTOCOL.md         # Linee guida usate dai revisori umani e gestione casi ambigui
│   │   ├── phase1_gt_site1_25pages.csv    # >=25 pagine annotate a mano per Sito 1 (valori attesi per attributo)
│   │   ├── phase1_gt_site2_25pages.csv    # >=25 pagine annotate a mano per Sito 2
│   │   ├── phase2_gt_schema_mapping.csv   # Mapping di riferimento definito a mano (sorgenti -> schema mediato)
│   │   ├── phase3_gt_pairs_200.csv        # >=200 coppie annotate a mano (incluso strato esplicito di hard negatives)
│   │   └── phase4_gt_5queries_top10.csv   # >=5 query x top-10 tabelle Wikipedia giudicate a mano (50+ giudizi)
│   │
│   ├── interim/                           # Output intermedi ispezionabili tra una fase e la successiva
│   │   ├── phase1_extracted/              # site1_xpath.csv, site1_llm.csv, site2_xpath.csv, site2_llm.csv
│   │   ├── phase2_aligned/                # public_csv_aligned.csv, site1_aligned.csv, site2_aligned.csv, mapping_pred_*.csv
│   │   ├── phase3_linkage/                # blocks_B1.csv, blocks_B2.csv, predictions_M1.csv, predictions_comem.csv, clusters.csv
│   │   └── phase4_wikipedia/              # top10_per_query.csv, extracted_wiki_tables/*.csv, join_audit_discarded.csv
│   │
│   └── final/                             # DELIVERABLE DATI PRINCIPALE
│       ├── integrated_table.csv           # Tabella integrata finale wide (no data fusion, provenienza per valore + Wikipedia)
│       └── integrated_provenance_long.csv # Vista normalizzata EAV (entity_id, attribute, value, source, source_record_id)
│
├── metrics/                               # Tutte le metriche di efficacia, efficienza e costo generate automaticamente
│   ├── llm_telemetry.jsonl                # Log append-only di ogni chiamata LLM (token in/out, latenza ms, modello, prompt_sha256, $)
│   ├── llm_cost_summary.csv               # Aggregato costi/token/latenze per fase e per modello
│   ├── phase1_extraction_eval.csv         # Precision, Recall, F1 per singolo attributo e macro/micro (XPath vs LLM)
│   ├── phase2_alignment_eval.csv          # Precision, Recall, F1 + violazioni vincoli globali (Valentine vs ReasonAlign)
│   ├── phase3_blocking_eval.csv           # Pair Completeness (PC), Reduction Ratio (RR), Pair Quality (PQ), tempo ms (B1 vs B2)
│   ├── phase3_matching_eval.csv           # Precision, Recall, F1 globale e su hard_negatives + tempi/costi (M1 vs ComEM)
│   ├── phase4_tablesearch_eval.csv        # P@5, P@10, Overlap, Containment, latenza (MergeOpt vs MergeOpt+LLM)
│   └── figures/                           # Grafici PNG/SVG ad alta risoluzione per Relazione e Slide
│
├── src/
│   └── idd_pipeline/
│       ├── __init__.py
│       ├── config.py                      # Caricamento YAML e path resolution
│       ├── llm_client.py                  # Client unificato LLM + Structured Outputs + telemetria automatica JSONL
│       ├── normalizers.py                 # Normalizzazione valori (date ISO, durate, valute, stringhe compatibili HW5)
│       ├── phase1_extraction/
│       │   ├── crawler.py                 # Verifica robots.txt (protego), rate-limiter, salvataggio .html.gz + manifest
│       │   ├── xpath_extractor.py         # Motore wrapper XPath offline (evoluto da Esercizi/main.py)
│       │   ├── llm_extractor.py           # Pruning HTML + estrazione LLM offline con schema Pydantic
│       │   └── evaluator.py               # Precision/Recall/F1 per attributo sulle 25+25 pagine ground truth
│       ├── phase2_alignment/
│       │   ├── valentine_matcher.py       # Wrapper baseline tradizionali (COMA, JaccardLevenshtein, DistributionBased)
│       │   ├── reasonalign_csp.py         # Implementazione ReasonAlign (segnali LLM + motore CSP R2-L da HW1)
│       │   ├── transformer.py             # Applicazione mapping e normalizzazione valori verso lo schema mediato
│       │   └── evaluator.py               # Precision/Recall/F1 mapping + conteggio violazioni #CV, #CE
│       ├── phase3_linkage/
│       │   ├── blockers.py                # Strategie B1 (Standard/Token), B2 (Sorted Neighbourhood / Q-gram), B3 (Embedding ANN)
│       │   ├── traditional_matcher.py     # Regole di similarità pesate (rapidfuzz) + classificatore ML supervisionato
│       │   ├── comem_matcher.py           # Framework ComEM (Top-k local filtering + LLM In-Context Selecting da HW2)
│       │   ├── cluster_resolver.py        # Costruzione classi di equivalenza entità multi-sorgente (CSV + Sito1 + Sito2)
│       │   └── evaluator.py               # PC, RR per blocking; P, R, F1 globale e su hard pairs per matching
│       ├── phase4_enrichment/
│       │   ├── jts_bridge.py              # Invocazione CLI/REST di HW5/target/jts.jar su HW5/index-enhanced
│       │   ├── wiki_table_loader.py       # Estrazione streaming delle tabelle scelte da tables.tar.gz (formato Mentor)
│       │   ├── llm_table_reranker.py      # Reranking semantico opzionale delle top-k tabelle restituite da MergeOpt
│       │   ├── integrator.py              # Assemblaggio finale NO-DATA-FUSION + Join Wikipedia + Provenienza per valore
│       │   └── evaluator.py               # Calcolo P@10 sulle >=5 query giudicate manualmente
│       └── viz/
│           └── plots.py                   # Generazione grafici comparativi efficacia/efficienza/costo
│
├── scripts/                               # Entry-point CLI numerati per esecuzione modulare fase per fase
│   ├── 01_run_crawl.py
│   ├── 02_run_phase1_extraction.py
│   ├── 03_run_phase2_alignment.py
│   ├── 04_run_phase3_linkage.py
│   ├── 05_run_phase4_enrichment.py
│   └── 06_generate_plots_and_tables.py
│
├── tests/                                 # Unit test pytest su normalizzatori, metriche, solver CSP e no-data-fusion
├── report/                                # Relazione finale (~10 pagine)
│   ├── RELAZIONE_PROGETTO_FINALE.md
│   └── pdf_style.css                      # Riutilizzato da HW4
└── slides/                                # Presentazione per la discussione orale
    ├── build_slides.py                    # Riutilizzato/adattato da HW1
    └── Presentazione_Progetto_Finale.pptx
```

---

### 4.3 Specifiche del Formato Finale *"No Data Fusion + Provenienza"* (`integrated_table.csv`)

Il vincolo centrale della Slide 7 prescrive:
> *"Niente data fusion: se le sorgenti danno valori diversi per la stessa entità, conservateli tutti, con la sorgente di provenienza. Risultato finale: identificatore di entità, attributi dello schema mediato, provenienza di ogni valore, attributi da Wikipedia."*

Per garantire contemporaneamente **leggibilità immediata in CSV** (Excel/Pandas) e **assenza totale di perdita informativa**, adottiamo una doppia vista sincronizzata:

1. **`data/final/integrated_table.csv` (Tabella Principale Wide — 1 riga per entità risolta `entity_id`)**:
   - **Colonne Identificative e di Lineage Record**:
     - `entity_id`: ID univoco canonico (es. `ENT_00001`).
     - `matched_sources`: elenco sorgenti in cui l'entità compare (es. `kaggle_movies|mymovies|comingsoon|wiki_oscars`).
     - `source_record_ids`: mappa chiave-ID locale (es. `kaggle_movies=27205;mymovies=59821;comingsoon=1842`).
   - **Colonne dello Schema Mediato (coppia `<attributo>` + `<attributo>__prov`)**:
     - Se tutte le sorgenti concordano sul valore normalizzato (es. `release_year = 2010`):
       - `release_year`: `2010`
       - `release_year__prov`: `kaggle_movies:2010|mymovies:2010|comingsoon:2010`
     - Se le sorgenti forniscono **valori discordanti** (es. durata theatrical `148` vs edizione `142`), **nessun valore viene sovrascritto o mediato**:
       - `runtime_min`: `148 || 142` *(tutti i valori distinti osservati)*
       - `runtime_min__prov`: `kaggle_movies:148|comingsoon:148|mymovies:142` *(mappa esatta valore-per-sorgente)*
   - **Colonne Arricchite da Wikipedia (prefisso `wiki_<tabella>_<attributo>` + `__prov`)**:
     - Esempio: `wiki_oscar_editing_result` (`Winner` / `Nominee`), `wiki_oscar_editing_editor` (`Lee Smith`), `wiki_oscar_editing__prov` (`wikipedia:Academy_Award_for_Best_Film_Editing#ref=3.7_2`).
2. **`data/final/integrated_provenance_long.csv` (Vista Relazionale Normalizzata EAV)**:
   - Schema `(entity_id, attribute_Group, attribute_name, normalized_value, raw_value, source_id, source_url_or_table_id)` per permettere query SQL/Pandas istantanee sul tasso di conflitto tra sorgenti (statistica preziosissima da inserire nella Relazione!).

---

## 5. Piano Esecutivo Fase per Fase (Fasi 1–4) e Piano di Valutazione

```mermaid
flowchart LR
    subgraph Sorgenti["Sorgenti Eterogenee"]
        CSV["Dataset Pubblico CSV\n(Licenza CC0)"]
        W1["Sito Web 1\n(>=500 pagine .html.gz)"]
        W2["Sito Web 2\n(>=500 pagine .html.gz)"]
        WIKI["Dump Wikipedia HW5\n(550.271 tabelle EN)"]
    end

    subgraph F1["Fase 1: Web Extraction"]
        EX_X["Wrapper XPath\n(lxml)"]
        EX_L["LLM Extractor\n(DOM Pruning + Pydantic)"]
    end

    subgraph F2["Fase 2: Schema Alignment"]
        AL_V["Baseline Valentine\n(COMA / Jaccard)"]
        AL_R["ReasonAlign CSP\n(LLM + Vincoli R2-L)"]
        NORM["Normalizzazione\n(Date, Unità, Testo)"]
    end

    subgraph F3["Fase 3: Record Linkage"]
        BLK["Blocking: B1 vs B2\n(PC & RR)"]
        MAT["Matching: Rules/ML vs ComEM\n(>=200 coppie + Hard Pairs)"]
    end

    subgraph F4["Fase 4: Table Search & Join"]
        JTS["HW5 MergeList / MergeOpt\n(+ LLM Reranker opz.)"]
        INT["Tabella Integrata CSV\n(No Data Fusion + Provenienza)"]
    end

    W1 & W2 --> EX_X & EX_L
    CSV & EX_X --> AL_V & AL_R --> NORM
    NORM --> BLK --> MAT
    MAT --> JTS
    WIKI --> JTS --> INT
```

---

### 5.1 Fase 1 — Estrazione dai Siti Web

- **Input**: Lista di $\ge 550$ URL di pagine di entità per ciascuno dei 2 siti web (totale $\ge 1.100$ pagine HTML salvate localmente in `data/raw_html/site1/` e `data/raw_html/site2/`, previa verifica automatica di `robots.txt` e salvataggio snapshot `robots.txt`).
- **Strategia di Campionamento URL (Cruciale per le Fasi 3 e 4!)**:
  - Per evitare che i 500 record del Sito 1, i 500 del Sito 2 e il CSV pubblico siano disgiunti (il che renderebbe banale o vuoto il Record Linkage!), selezioniamo gli URL a partire da una **popolazione target condivisa** (es. ~600–700 entità note pre-2017 presenti nei cataloghi/indici dei siti + ~100 entità specifiche di ciascun sito non presenti nell'altro, così da testare sia i veri positivi sia i veri negativi in Fase 3!).
- **Confronto Tecnico (Tradizionale vs LLM)**:
  1. **Metodo Principale su Scala Completa (1.100+ pagine) — Wrapper XPath (`xpath_extractor.py`)**: Regole XPath progettate manualmente ispezionando 5 pagine di training per sito (escluse dal test set di valutazione!), eseguite offline sull'intero dump `.html.gz`.
  2. **Metodo di Confronto LLM (`llm_extractor.py`)**: Eseguito almeno sul **test set completo annotato (50 pagine = 25 Sito 1 + 25 Sito 2)** — o su un campione di 100–200 pagine per stimare con precisione throughput e costi di scala — applicando pulizia DOM (`<script>`, `<style>`, `<nav>`, `<svg>` rimossi) e *Structured Outputs* (`gpt-4o-mini` o `gemini-2.5-flash`, `temperature=0`).
- **Protocollo di Annotazione Manuale (`phase1_gt_site1_25pages.csv`, `phase1_gt_site2_25pages.csv`)**:
  - **Campionamento**: Estrazione casuale stratificata (`seed=42`) di **30 pagine per sito** ($\ge 25$ richieste, tenendo 5 pagine separate per il design iniziale degli XPath così da evitare data leakage/overfitting del wrapper sul test set!). Lo stratificato include pagine ricche di tutti gli attributi e pagine con campi opzionali mancanti.
  - **Workflow Human-in-the-Loop**: Uno script pre-compila una bozza CSV affiancando testo visibile della pagina e proposta preliminare; un membro del gruppo apre il file `.html` locale nel browser, verifica/corregge a mano ogni cella e firma le colonne `verified_by` e `verification_notes`.
  - **Formato CSV Ground Truth**: `page_id,url,attribute_name,ground_truth_value,is_present_in_page,verified_by,notes`.
- **Metriche Calcolate Automaticamente (`phase1_extraction/evaluator.py`)**:
  - Per **singolo attributo $a$** di ciascun sito:
    - $TP_a$: pagina in cui l'attributo è presente ed estratto correttamente (calcolato sia in **Exact Normalized Match** sia in **Token-level F1 $\ge 0.9$** per liste come il cast).
    - $FP_a$: valore estratto errato oppure valore estratto quando nella pagina l'attributo è assente (`null`).
    - $FN_a$: attributo presente nella pagina ma non estratto (`null`) o estratto errato.
    - $\text{Precision}_a = \frac{TP_a}{TP_a + FP_a}$, $\quad \text{Recall}_a = \frac{TP_a}{TP_a + FN_a}$, $\quad F1_a = \frac{2 \cdot P_a \cdot R_a}{P_a + R_a}$.
  - **Efficienza e Costi**: Tempo medio ms/pagina, token medi input/output per pagina, costo totale USD per 50 e proiezione per 1.000 pagine.

---

### 5.2 Fase 2 — Allineamento degli Schemi e Normalizzazione dei Valori

- **Input**: 3 tabelle sorgente grezze (`public_dataset.csv` con ~15–20 colonne, `site1_extracted.csv` con ~10–12 colonne, `site2_extracted.csv` con ~10–12 colonne → ~35–45 attributi sorgente totali).
- **Definizione dello Schema Mediato (`configs/mediated_schema.yaml`)**:
  - ~10–12 attributi canonici ben tipizzati (es. per *Film*: `title`, `original_title`, `release_year`, `director`, `cast`, `runtime_min`, `genres`, `production_country`, `production_company`, `budget_usd`, `box_office_usd`, `rating_score`).
- **Confronto Tecnico (Tradizionale vs LLM/*ReasonAlign*)**:
  1. **Baseline Tradizionali (`valentine_matcher.py`)**: Esecuzione di `Valentine` con **JaccardLevenshtein** (schema-only), **DistributionBased** (instance-only) e **COMA** (hybrid schema+instance) tra ciascuna sorgente e lo schema mediato (o tra tutte le coppie di sorgenti).
  2. **Metodo LLM + Vincoli Simbolici (`reasonalign_csp.py` da `HW1`)**:
     - *Step 1*: Prompt zero-shot all'LLM con i nomi degli attributi e 5 valori campione non-nulli per colonna per generare descrizioni semantiche e matrice di affinità soft $E$.
     - *Step 2*: Risolutore CSP deterministico `R2-L` che impone: (i) **Chiusura transitiva di equivalenza**, (ii) **Cardinalità 1-a-1 intra-sorgente** (due attributi distinti della stessa sorgente, es. `title_it` e `original_title`, oppure `budget` e `revenue`, non possono collassare sullo stesso attributo canonico a meno di regola di concatenazione esplicita), (iii) **Compatibilità di tipo/unità** (`NUMERIC_YEAR` $\neq$ `NUMERIC_CURRENCY` $\neq$ `PERSON_NAME`).
- **Normalizzazione dei Valori (`normalizers.py`)**:
  - Date → anno intero `YYYY` e data ISO `YYYY-MM-DD`; Durate → intero in minuti (`"2h 28m"` / `"148 min"` → `148`); Nomi persone/liste → ordine canonico `Nome Cognome` separato da `|`, pulizia spazi/accenti; Valute → conversione/tag valuta esplicito (`USD`, `EUR`); Rating → normalizzazione su scala `[0, 10]` conservando anche il valore nativo nella provenienza!
- **Protocollo di Annotazione Manuale (`phase2_gt_schema_mapping.csv`)**:
  - Creazione manuale a consenso tra i membri del gruppo di tutte le corrispondenze vere `(source_name, source_column, mediated_attribute, transformation_rule, notes)`.
- **Metriche Calcolate Automaticamente (`phase2_alignment/evaluator.py`)**:
  - Sia $\mathcal{M}^*$ l'insieme delle coppie `(source_col, mediated_attr)` nel mapping di riferimento e $\hat{\mathcal{M}}$ quello predetto dal metodo automatico:
    $$\text{Precision} = \frac{|\hat{\mathcal{M}} \cap \mathcal{M}^*|}{|\hat{\mathcal{M}}|}, \quad \text{Recall} = \frac{|\hat{\mathcal{M}} \cap \mathcal{M}^*|}{|\mathcal{M}^*|}, \quad F1 = \frac{2PR}{P+R}$$
  - Metriche strutturali di *ReasonAlign*: numero di violazioni di chiusura (`#CV`) e conflitti di cardinalità (`#CE`) pre- e post-ragionamento `R2-L`, tempo di esecuzione e costo API LLM.

---

### 5.3 Fase 3 — Record Linkage (Blocking + Matching)

- **Input**: Le 3 tabelle allineate allo schema mediato ($S_{\text{csv}}, S_{\text{web1}}, S_{\text{web2}}$). Il linkage viene eseguito per integrare i record comuni attraverso le sorgenti ($S_{\text{web1}} \leftrightarrow S_{\text{csv}}$, $S_{\text{web2}} \leftrightarrow S_{\text{csv}}$, $S_{\text{web1}} \leftrightarrow S_{\text{web2}}$, con risoluzione transitiva controllata dei cluster).
- **Parte 3A — Confronto tra Almeno 2 Strategie di Blocking (`blockers.py`)**:
  - **Strategia B1 (*Standard / Composite Key Blocking*)**: Chiave bloccante su `(release_year_bucket ±1, first_3_chars_normalized_director)` unita in multi-pass con `(release_year, normalized_title_prefix_4)` per tollerare errori su uno dei due campi.
  - **Strategia B2 (*Token Q-Gram / Sorted Neighbourhood o Semantic Embedding Blocking*)**:
    - *Variante Lessicale*: `SortedNeighbourhood` (`window=9`) su chiave ordinata `year + title_tokens` + `TokenBlocking` con pruning di stop-token ad alta frequenza (Meta-Blocking Weighted Edge Pruning da `pyJedAI`).
    - *Variante Densa (opzionale 3° confronto ad alto impatto)*: Top-$K$ ($K=10$) Nearest Neighbors con `sentence-transformers` (`paraphrase-multilingual-MiniLM-L12-v2`) su stringa `"<title> (<original_title>) - <director> (<year>)"` per catturare match cross-linguali dove ogni prefisso del titolo fallisce.
  - **Metriche di Blocking** (calcolate rispetto alla Ground Truth delle coppie e ad eventuali ID esterni nascosti durante il linkage ma usati solo ex-post per la stima estesa):
    $$\text{Reduction Ratio (RR)} = 1 - \frac{|C|}{|S_A| \times |S_B|}, \qquad \text{Pair Completeness (PC)} = \frac{|C \cap M^*|}{|M^*|}, \qquad \text{Pair Quality (PQ)} = \frac{|C \cap M^*|}{|C|}$$
    dove $C$ è l'insieme delle coppie candidate generate dal blocker e $M^*$ l'insieme dei veri match nella ground truth.

- **Parte 3B — Confronto tra Almeno 2 Metodi di Matching (`traditional_matcher.py` vs `comem_matcher.py`)**:
  1. **Metodo M1 (Tradizionale — Regole di Similarità + ML Supervisionato Classico)**:
     - Vettore di feature di similarità per coppia: `jaro_winkler(title)`, `token_sort_ratio(original_title)`, `year_diff_abs`, `jaccard(director_tokens)`, `jaccard(cast_top3)`, `abs_diff(runtime_min)`.
     - Valutato sia come **Rule-Based** (combinazione lineare pesata + vincoli hard con soglia $\theta$) sia come **Random Forest / Logistic Regression** (valutato in Stratified 5-Fold Cross-Validation o split dedicato, senza mai fare data leakage sul test set!).
  2. **Metodo M2 (LLM — Framework *ComEM* da `HW2`, `tshu-w/ComEM`)**:
     - Dato un record ancora $r \in S_{\text{web}}$ e i suoi candidati dal blocker $C(r)$:
       - *Stage 1 (Filtering & Ranking)*: Lo scorer locale ordina i candidati e trattiene i **top-$k$ ($k=5$)**.
       - *Stage 2 (In-Context Selecting)*: Singola chiamata LLM ($O(1)$) che riceve l'ancora $r$ e la lista numerata `[1..5]` dei candidati più l'opzione `[0] Nessun match valido`, restituendo l'indice scelto e una breve motivazione JSON.
     - *Bonus sperimentale da `HW2`*: Sullo stesso campione di 200+ coppie, confrontiamo anche **LLM Pairwise *Matching*** ($O(k)$ chiamate binarie Sì/No) contro **ComEM *Selecting*** ($O(1)$ chiamata contestuale) per misurare sul nostro dominio reale sia il risparmio di token/costo sia la riduzione dei falsi positivi su record simili!

- **Protocollo Rigoroso di Annotazione Manuale delle $\ge 200$ Coppie (incluse Coppie Difficili)**:
  - Costruiamo un dataset di valutazione **`phase3_gt_pairs_200.csv` di 250 coppie** (superando il minimo di 200 per avere margine statistico), stratificato esplicitamente in **4 categorie bilanciate**:
    1. **`easy_match` (~60 coppie)**: Stessa entità con piccole variazioni di punteggiatura/formattazione.
    2. **`hard_match` (~40 coppie)**: Stessa entità con **forte eterogeneità superficiale** (es. titolo solo in italiano vs titolo inglese senza `original_title`, durata discordante di 6–10 minuti, nome regista abbreviato o traslitterato, anno sfasato di $\pm 1$ tra festival e uscita sala).
    3. **`hard_non_match` (~90 coppie — requisito esplicito del docente!)**: Record **molto simili lessicalmente o strutturalmente che NON sono la stessa entità**, campionati specificamente cercando coppie ad alta similarità Jaro-Winkler/embedding ($\text{sim} \in [0.70, 0.95]$) ma distinte:
       - *Esempio Film*: **Remake omonimi** (*"Suspiria" (1977, Dario Argento)* vs *"Suspiria" (2018, Luca Guadagnino)*; *"Psycho" (1960)* vs *"Psycho" (1998)*; *"Scarface" (1932)* vs *"Scarface" (1983)*), **Sequel con titoli quasi identici** (*"The Godfather"* vs *"The Godfather: Part II"*; *"Kill Bill: Vol. 1"* vs *"Kill Bill: Vol. 2"*), **Omonimie nello stesso anno o stesso regista**.
    4. **`easy_non_match` (~60 coppie)**: Coppie non-match ordinarie all'interno dello stesso blocco (es. stesso anno di uscita, film diversi).
  - **Workflow di Verifica Umana**: L'LLM può proporre un'etichetta preliminare `llm_suggested_label`, ma **ogni singola riga delle 250 coppie viene ispezionata a mano da due membri del gruppo** (calcolando anche il **Cohen's Kappa** di inter-annotator agreement da riportare nella relazione!).
  - **Schema CSV `phase3_gt_pairs_200.csv`**: `pair_id,left_source,left_id,right_source,right_id,left_summary,right_summary,stratum,llm_proposal,human_label_0_1,verified_by,disagreement_resolved,notes`.
- **Metriche di Matching**: `Precision`, `Recall`, `F1` globali sulle 250 coppie + **breakdown specifico sul sottoinsieme `hard_match` + `hard_non_match`**, latenza totale di inferenza e costo API in USD.

---

### 5.4 Fase 4 — Ricerca di Tabelle e Arricchimento (Wikipedia `HW5`)

- **Input**: Colonne della tabella integrata prodotta in Fase 3 + indice Lucene `HW5/index-enhanced` (`550.271` tabelle Wikipedia) + archivio `HW5/data/tables.tar.gz`.
- **Esecuzione delle $\ge 5$ Query Top-K (`jts_bridge.py`)**:
  - Formuliamo **6 query distinte** (superando il minimo di 5) estraendo i valori distinti di diverse colonne/sottoinsiemi semantici della tabella integrata, ad esempio:
    - `Q1`: Colonna `original_title` (tutti i titoli originali integrati).
    - `Q2`: Colonna `original_title` filtrata sui film vincitori/candidati o top box-office (per analizzare l'effetto della selettività di $|Q|$ sull'overlap!).
    - `Q3`: Colonna `director` (registi delle entità integrate → cerca tabelle di filmografie/premi registi!).
    - `Q4`: Colonna `production_company` (studi cinematografici → arricchisci con sede/fondazione dello studio!).
    - `Q5`: Colonna `lead_actor` (attori principali).
    - `Q6`: Colonna `production_country` (nazioni di produzione → statistiche industria cinematografica per paese).
  - Ogni query viene eseguita con `MergeOptSearcher` (`--normalizer enhanced --tie-break size --same-type --k 10`, più top-20 per l'esperimento di reranking LLM opzionale), verificando l'equivalenza 100% con `MergeListSearcher`.
- **Protocollo di Valutazione Manuale (`phase4_gt_5queries_top10.csv`)**:
  - Per ciascuna delle $\ge 5$ query, ispezioniamo manualmente le **prime 10 tabelle restituite** (almeno **50–60 tabelle giudicate a mano**), estraendo da `tables.tar.gz` l'URL DBpedia (`referenceContext`), le intestazioni di tutte le colonne e le prime 10 righe della tabella Wikipedia.
  - Ogni tabella restituita riceve un giudizio strutturato su 3 livelli:
    - `join_sensato = 1` (**Semanticamente Joinabile 1:1 o N:1**): la colonna matchata rappresenta la stessa entità/chiave esterna coerente e la tabella aggiunge attributi informativi sensati (es. premi Oscar/BAFTA vinti dal film, oppure sede/anno fondazione della casa di produzione).
    - `join_sensato = 0` con categoria di scarto esplicita (**Tassonomia dei Join Scartati** per la Relazione!):
      1. `SYNTACTIC_HOMONYMY`: sovrapposizione puramente lessicale tra tipi di entità incompatibili (es. titoli di canzoni/album/episodi YouTube *Everything Wrong With...* omonimi dei film).
      2. `GRANULARITY_MISMATCH_1_TO_N`: la colonna contiene effettivamente i valori query, ma ogni riga è un evento secondario non aggregabile senza cambiare l'entità primaria (es. calendario singole partite o singole uscite Blu-ray regionali).
      3. `REDUNDANT_OR_NO_NEW_ATTRIBUTES`: tabella valida ma priva di colonne informative aggiuntive rispetto allo schema mediato.
  - **Metriche Fase 4**: **Precision@5 (`P@5`)**, **Precision@10 (`P@10`)**, `Mean Overlap@10`, `Mean Containment@10`, latenza media query in ms (confrontando `MergeList`/`MergeOpt` puro vs `MergeOpt + LLM Semantic Reranker`).
- **Arricchimento Effettivo (`integrator.py`)**:
  - Selezioniamo **almeno 2 (idealmente 3) tabelle Wikipedia** ad alta copertura e alta qualità semantica (es. tabelle di premi cinematografici Oscar/BAFTA/Golden Globe su `original_title` + tabella attributi case di produzione o registi), eseguiamo il Left Equi-Join sui token normalizzati (`Normalizers.enhanced()`), aggiungiamo i nuovi attributi alla `integrated_table.csv` con provenienza esplicita `wikipedia:<dbpedia_resource_id>` e documentiamo nel dettaglio i join sintattici scartati con esempi reali di righe.

---

### 5.5 Tracciamento Trasversale Obbligatorio degli LLM (`llm_client.py`)

Ogni invocazione LLM in qualsiasi fase passa attraverso un unico decoratore Python `TrackedLLMClient` che:
1. Carica il template prompt esclusivamente da `configs/prompts/<prompt_id>.yaml` e ne calcola `prompt_sha256`.
2. Registra automaticamente in `metrics/llm_telemetry.jsonl`:
   ```json
   {
     "call_id": "uuid4",
     "timestamp_utc": "2026-12-...",
     "phase": "phase3_matching",
     "method": "comem_selecting_k5",
     "model": "gpt-4o-mini-2024-07-18",
     "prompt_id": "phase3_comem_selecting_v1",
     "prompt_sha256": "a94f...",
     "temperature": 0.0,
     "input_tokens": 612,
     "output_tokens": 38,
     "latency_ms": 742.5,
     "cost_usd": 0.000114
   }
   ```
3. Genera automaticamente `metrics/llm_cost_summary.csv` con il confronto diretto **Tradizionale vs LLM** su tre assi ortogonali: **Efficacia ($P, R, F1$)**, **Efficienza (latenza ms/record e tempo totale)** e **Costo (\$ USD e token totali)**.

---

## 6. Roadmap Operativa, Milestone, Checklist di Verifica e Gestione Rischi

### 6.1 Roadmap per Milestone e Dipendenze

| Milestone | Titolo | Dipendenze | Criteri Oggettivi di Accettazione (Definition of Done) |
| :---: | :--- | :---: | :--- |
| **M0** | **Scelta Dominio, Verifica `robots.txt` e Setup Repo** | Approvazione Piano | Dominio confermato; `SOURCES_LICENSES.md` compilato con URL e licenza (`CC0`); snapshot `robots.txt` dei 2 siti salvati e verificati; scheletro `progetto finale/` inizializzato con `pyproject.toml` e `TrackedLLMClient` testato. |
| **M1** | **Crawling Cortese e Fase 1 (Estrazione Web)** | M0 | $\ge 500$ pagine `.html.gz` scaricate per Sito 1 e $\ge 500$ per Sito 2 + `crawl_manifest.csv`; $\ge 25+25$ pagine di test annotate e verificate a mano in `data/annotations/`; wrapper XPath eseguito su tutte le 1.000+ pagine; estrattore LLM eseguito sul benchmark di confronto; `metrics/phase1_extraction_eval.csv` generato con $P, R, F1$ per attributo. |
| **M2** | **Fase 2 (Schema Alignment & Normalizzazione)** | M1 | `mediated_schema.yaml` congelato; ground truth `phase2_gt_schema_mapping.csv` verificata a mano; confronto `Valentine` vs `ReasonAlign (R2-L)` completato con $P, R, F1$, `#CV`, `#CE` salvati in `metrics/phase2_alignment_eval.csv`; 3 CSV sorgente allineati e normalizzati. |
| **M3** | **Fase 3 (Record Linkage: Blocking + Matching)** | M2 | $\ge 2$ strategie di blocking eseguite con `Pair Completeness` e `Reduction Ratio` in `metrics/phase3_blocking_eval.csv`; $\ge 200$ coppie (target 250 con strato esplicito `hard_non_match`) annotate e verificate a mano in `phase3_gt_pairs_200.csv`; confronto `Traditional (Rules/ML)` vs `ComEM (LLM)` salvato in `metrics/phase3_matching_eval.csv` con breakdown sulle coppie difficili e costi API. |
| **M4** | **Fase 4 (Wikipedia Table Search & Join No-Data-Fusion)** | M3 + `HW5` | $\ge 5$ query eseguite su `HW5/index-enhanced` (`MergeList`/`MergeOpt`); top-10 tabelle per query giudicate a mano (`50+` giudizi in `phase4_gt_5queries_top10.csv` con `P@10`); join eseguito con $\ge 2$ tabelle Wikipedia; casi di join sintattici scartati documentati; `data/final/integrated_table.csv` generato e validato (0 data fusion, 100% valori con provenienza). |
| **M5** | **Audit Riproducibilità, Relazione (~10 pag.) e Slide** | M1–M4 | Riesecuzione clean di `run_all.ps1` da zero (partendo dal dump `.html.gz` locale) completata senza errori; tutti i grafici generati in `metrics/figures/`; Relazione tecnica (~10 pagine) compilata in PDF; Slide orali generate e verificate da tutti i membri del gruppo. |

---

### 6.2 Matrice dei Rischi e Strategie di Mitigazione

| Rischio Identificato | Probabilità | Impatto | Strategia di Mitigazione Preventiva |
| :--- | :---: | :---: | :--- |
| **1. Blocchi anti-scraping / WAF o restrizioni `robots.txt` su uno dei siti scelti** | Media | Alto | **Pre-flight check in M0** su 10 pagine campione verificando prima `robots.txt` (`protego`) e assenza di CAPTCHA/Cloudflare Turnstile. Per ciascun dominio candidato abbiamo già individuato **3+ siti alternativi SSR** (es. `MYmovies`, `ComingSoon`, `AFI Catalog`, `The Numbers`) e rate-limiting conservativo (`2.5s + jitter`). |
| **2. Scarsa sovrapposizione di entità tra i 2 siti web, il CSV pubblico e Wikipedia (`2016-10`)** | Media | Critico | **Guided Entity Seeding in M0/M1**: invece di scaricare 500 pagine casuali recenti (es. film 2025 assenti nel dump Wikipedia 2016!), campioniamo gli URL dei 2 siti a partire da una lista seed di ~600 entità storiche/note pre-2017 (più una quota di non-overlap intenzionale del ~15–20% per testare i veri negativi). |
| **3. Dimensione eccessiva della repository GitHub pubblica (`>100 MB` per file)** | Alta | Medio |- Il dump HTML di 1.100 pagine compresso in `.html.gz` occupa **solo ~25–35 MB totali** e può stare direttamente nel repo Git (o in un singolo archivio `raw_html_dump.tar.gz` `<50 MB`)!<br>- `tables.tar.gz` (1,03 GB di `HW5`) e il CSV Kaggle grezzo NON vengono committati in Git: `data/external/download_sources.py` (riutilizzando `HW5/scripts/download-dataset.ps1`) li scarica automaticamente con verifica checksum SHA-256. |
| **4. Esplosione costi o latenza delle chiamate API LLM** | Bassa-Media | Medio | - **Pruning HTML** prima dell'estrazione LLM (-85% token).<br>- Architettura **ComEM** in Fase 3: invece di $O(|C|)$ chiamate pairwise, pre-filtra localmente i top-5 candidati e fa **1 sola chiamata `Selecting`** per record ancora (~500–800 chiamate corte totali, costo stimato sull'intero progetto **< \$1.50** con `gpt-4o-mini` o `gemini-2.5-flash`!).<br>- Caching deterministico su disco (`sqlite`/`jsonl` indicizzato per `sha256(model + prompt + input)`) così le riesecuzioni costano **\$0.00**. |
| **5. Domande individuali all'orale su componenti sviluppate da altri membri** *(nota lezione 04/12/2026)* | Certa | Alto | Codice modulare con contratti chiari, `README.md` didattico per ogni fase, notebook/script di ispezione degli errori e revisione incrociata (cross-annotation) in cui **ogni membro del gruppo annota campioni di tutte e 4 le fasi**. |

---

### 6.3 Checklist Finale di Conformità ai Requisiti del Docente

- [ ] Almeno **1 dataset pubblico** scaricabile con URL e **licenza esplicita** documentati.
- [ ] Almeno **2 siti web data-intensive** senza login, **$\ge 500$ pagine di entità estratte per sito**, rispetto documentato di `robots.txt`/ToS/rate-limit, **dump locale delle pagine conservato**.
- [ ] **Fase 1**: Motivazione wrapper vs LLM + `Precision` e `Recall` **per singolo attributo** su **$\ge 25$ pagine per sito annotate a mano**.
- [ ] **Fase 2**: Schema mediato + mapping + normalizzazione valori + `Precision` e `Recall` del metodo automatico rispetto al mapping manuale di riferimento.
- [ ] **Fase 3**: Confronto di **$\ge 2$ strategie di blocking** (`Pair Completeness` e `Reduction Ratio`) + confronto di **$\ge 2$ metodi di matching** (`Precision`, `Recall`, `F1`) su **$\ge 200$ coppie annotate a mano incluse coppie difficili**.
- [ ] **Fase 4**: Colonne della tabella integrata usate come query su Wikipedia (`HW5` `MergeList`/`MergeOpt`) + giudizio manuale delle **top-10 tabelle per $\ge 5$ query** + **join effettivo con $\ge 2$ tabelle** + discussione approfondita dei **join scartati perché solo sintattici**.
- [ ] **Regole LLM**: Modello esatto e prompt salvati/versionati, costo in token/chiamate/tempi tracciato, confronto diretto con metodo non-LLM sulle stesse metriche in almeno una fase (nel nostro piano: **in tutte le fasi 1, 2, 3 e opzionalmente 4!**), verifica umana obbligatoria di tutte le ground truth.
- [ ] **Tabella Finale CSV**: Identificatore di entità, attributi dello schema mediato, **niente data fusion** (tutti i valori discordanti conservati con la **provenienza di ogni valore**), attributi aggiunti da Wikipedia.
- [ ] **Repository Pubblica**: Dati + tutte le annotazioni a mano in CSV + Codice con istruzioni per rieseguire ogni fase + Relazione (~10 pagine) + Slide per l'orale.
