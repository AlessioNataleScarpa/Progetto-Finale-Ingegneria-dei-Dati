# Macro compiti

Situazione al 28/12/2026. I minimi vengono dalla consegna.

| # | Compito | C'è già | Manca |
|---|---|---|---|
| 1 | **Estrazione** | wrapper XPath, test, CSV completi (1026 film ComingSoon, 570 Movieplayer) | compilare `ann_estrazione.csv` (750 celle, già pronto); precision e recall per attributo |
| 2 | **Allineamento** (HW1) | proposta di 16 colonne, CSV Kaggle controllato | lettura di Kaggle; variante di ReasonAlign; normalizzazione; mapping a mano; precision e recall |
| 3 | **Record linkage** (HW2) | formato dei file | 2 strategie di blocking; 2 metodi di matching (regole e ComEM); 200 coppie annotate; metriche; tabella integrata |
| 4 | **Wikipedia** (HW5) | motore di ricerca, dump e indice provati (sul PC di Alessio Pecilli) | 5 query sulla tabella integrata; 50 tabelle giudicate; lettura delle tabelle trovate; join con almeno 2; join scartati |
| 5 | **Consegna** | README, fonti e licenze | istruzioni complete, eventuale Docker, relazione di circa 10 pagine, slide |

## Proposta di divisione in tre

| Persona | Compiti | Può iniziare |
|---|---|---|
| **A** | annotazioni e metriche della fase 1, poi tutta la fase 2 | subito, con i CSV già nella repo |
| **B** | tutta la fase 3 | subito, con il mapping fatto a mano su pochi film |
| **C** | tutta la fase 4 | subito, usando i titoli Kaggle come query di prova |
| **Tutti** | relazione e slide della propria fase; una parte delle annotazioni di ogni fase | alla fine; le annotazioni prima possibile |

La fase 3 è la più pesante. La fase 2 si può alleggerire: con tre sorgenti e poche colonne basta una variante ridotta di ReasonAlign.

Ognuno deve saper spiegare anche le fasi degli altri: per questo le annotazioni si dividono tra tutti.

## Da decidere insieme, prima di iniziare

1. **Le 16 colonne comuni** e il formato dei CSV: [PROPOSTA_COLONNE_E_CSV.md](PROPOSTA_COLONNE_E_CSV.md).
2. **Quale LLM usare.** La consegna chiede di dichiarare modello, prompt e costo, e di confrontarlo in almeno una fase con un metodo senza LLM. Il posto naturale è la fase 3.
3. **Email al professore** su siti usati e pagine HTML.

## Regola per non pestarsi i piedi

Ognuno lavora nella cartella della propria fase e su un proprio ramo git. Se cambia il formato di un CSV in `dati/`, avvisa gli altri.

## Gli altri homework

L'**HW4** (ricerca di testo nelle notizie di Wikinews) non è incluso: nessuna fase della consegna cerca testo libero. Resta su [IDD-HW4](https://github.com/Alessio-Pecilli/IDD-HW4).
