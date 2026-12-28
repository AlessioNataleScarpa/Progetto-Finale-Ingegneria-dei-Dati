# Macro compiti

Situazione al 28/12/2026. I minimi vengono dalla consegna.

| # | Compito | C'è già | Manca |
|---|---|---|---|
| 1 | **Estrazione** | wrapper XPath, test, CSV completi (1026 film ComingSoon, 570 Movieplayer) | verificare a mano `ann_estrazione.csv` (750 celle), poi lanciare `valuta_estrazione.py` |
| 2 | **Allineamento** (HW1) | lettura di Kaggle, 5 metodi confrontati (compreso ReasonAlign), normalizzazione, metriche | verificare a mano `ann_mapping.csv` (59 colonne) |
| 3 | **Record linkage** (HW2) | 2 strategie di blocking, 5 metodi di matching (compreso ComEM), metriche, tabella integrata | verificare a mano `ann_coppie.csv` (300 coppie), poi rilanciare valutazione e integrazione |
| 4 | **Wikipedia** (HW5) | 7 query, 70 tabelle giudicate, join con 6 tabelle, join scartati discussi, metriche, `integrata_finale.csv` | verificare a mano `ann_tabelle.csv` (70 tabelle) e `ann_join.csv` (120 abbinamenti) |
| 5 | **Consegna** | README, fonti e licenze, bozza di relazione (10 pagine) e slide (12) | aggiornare i numeri dopo le verifiche, rileggere, email al professore |

## Proposta di divisione in tre

| Persona | Compiti | Può iniziare |
|---|---|---|
| **A** | verifica delle annotazioni della fase 1; rilettura della relazione, fasi 1 e 2 | subito |
| **B** | verifica di mapping e coppie; rilettura della relazione, fase 3 | subito |
| **C** | verifica di tabelle e join; rilettura della relazione, fase 4 | subito |
| **Tutti** | esposizione della propria fase; una parte delle annotazioni di ogni fase | alla fine; le annotazioni prima possibile |

Il codice è completo: restano la verifica delle annotazioni e la rilettura di relazione e slide. Se una verifica cambia le etichette della fase 3, vanno rilanciate anche `integra.py` e la fase 4.

Ognuno deve saper spiegare anche le fasi degli altri: per questo le annotazioni si dividono tra tutti.

## Da decidere insieme, prima di iniziare

1. **Le 16 colonne comuni** e il formato dei CSV: [PROPOSTA_COLONNE_E_CSV.md](PROPOSTA_COLONNE_E_CSV.md).
2. **Va bene il modello locale?** Le fasi 2, 3 e 4 usano `qwen3.5:4b` con Ollama, a costo zero, e lo confrontano con metodi senza LLM. Prompt, risposte e tempi sono in `dati/llm/chiamate.jsonl`.
3. **Email al professore** su siti usati e pagine HTML.

## Regola per non pestarsi i piedi

Ognuno lavora nella cartella della propria fase e su un proprio ramo git. Se cambia il formato di un CSV in `dati/`, avvisa gli altri.

## Gli altri homework

L'**HW4** (ricerca di testo nelle notizie di Wikinews) non è incluso: nessuna fase della consegna cerca testo libero. Resta su [IDD-HW4](https://github.com/Alessio-Pecilli/IDD-HW4).
