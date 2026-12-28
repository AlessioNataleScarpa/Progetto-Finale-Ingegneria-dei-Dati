# Macro compiti

Situazione al 28/12/2026. I minimi vengono dalla consegna.

| # | Compito | C'è già | Manca |
|---|---|---|---|
| 1 | **Estrazione** | wrapper XPath, test, CSV completi (1026 film ComingSoon, 570 Movieplayer) | compilare `ann_estrazione.csv` (750 celle, già pronto), poi lanciare `valuta_estrazione.py` |
| 2 | **Allineamento** (HW1) | lettura di Kaggle, 5 metodi confrontati (compreso ReasonAlign), normalizzazione, metriche | verificare a mano `ann_mapping.csv` (59 colonne) |
| 3 | **Record linkage** (HW2) | 2 strategie di blocking, 5 metodi di matching (compreso ComEM), metriche, tabella integrata | verificare a mano `ann_coppie.csv` (300 coppie), poi rilanciare valutazione e integrazione |
| 4 | **Wikipedia** (HW5) | motore di ricerca, dump e indice provati (sul PC di Alessio Pecilli) | 5 query sulla tabella integrata; 50 tabelle giudicate; lettura delle tabelle trovate; join con almeno 2; join scartati |
| 5 | **Consegna** | README, fonti e licenze | istruzioni complete, eventuale Docker, relazione di circa 10 pagine, slide |

## Proposta di divisione in tre

| Persona | Compiti | Può iniziare |
|---|---|---|
| **A** | annotazioni della fase 1; relazione delle fasi 1 e 2 | subito |
| **B** | verifica di mapping e coppie; relazione della fase 3 | subito |
| **C** | tutta la fase 4 | subito, con `dati/3_integrati/integrata.csv` |
| **Tutti** | relazione e slide della propria fase; una parte delle annotazioni di ogni fase | alla fine; le annotazioni prima possibile |

Resta soprattutto la fase 4: se C è in ritardo, gli altri lo aiutano con i giudizi sulle 50 tabelle.

Ognuno deve saper spiegare anche le fasi degli altri: per questo le annotazioni si dividono tra tutti.

## Da decidere insieme, prima di iniziare

1. **Le 16 colonne comuni** e il formato dei CSV: [PROPOSTA_COLONNE_E_CSV.md](PROPOSTA_COLONNE_E_CSV.md).
2. **Va bene il modello locale?** Le fasi 2 e 3 usano `qwen3.5:4b` con Ollama, a costo zero, e lo confrontano con metodi senza LLM. Prompt, risposte e tempi sono in `dati/llm/chiamate.jsonl`.
3. **Email al professore** su siti usati e pagine HTML.

## Regola per non pestarsi i piedi

Ognuno lavora nella cartella della propria fase e su un proprio ramo git. Se cambia il formato di un CSV in `dati/`, avvisa gli altri.

## Gli altri homework

L'**HW4** (ricerca di testo nelle notizie di Wikinews) non è incluso: nessuna fase della consegna cerca testo libero. Resta su [IDD-HW4](https://github.com/Alessio-Pecilli/IDD-HW4).
