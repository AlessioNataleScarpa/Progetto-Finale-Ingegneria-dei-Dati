# Macro compiti

Situazione al 01/01/2027. I minimi vengono dalla consegna.

| # | Compito | C'è già | Manca |
|---|---|---|---|
| 1 | **Estrazione** | wrapper XPath, test, CSV completi (1026 film ComingSoon, 570 Movieplayer) | niente: etichette controllate |
| 2 | **Allineamento** (HW1) | lettura di Kaggle, 5 metodi confrontati (compreso ReasonAlign), normalizzazione, metriche | niente: etichette controllate |
| 3 | **Record linkage** (HW2) | 2 strategie di blocking, 5 metodi di matching (compreso ComEM), metriche, tabella integrata; secondo esperimento con Gemini | niente: etichette controllate |
| 4 | **Wikipedia** (HW5) | 7 query, 70 tabelle giudicate, join con 6 tabelle, join scartati discussi, metriche, `integrata_finale.csv` | niente: etichette controllate |
| 5 | **Consegna** | README, fonti e licenze, bozza di relazione (10 pagine) e slide (29) | rileggere, provare l'esposizione, email al professore |

## Che cosa resta

1. Rileggere tutti la relazione e provare l'esposizione: ognuno deve saper spiegare anche le fasi degli altri.
2. Mandare al professore l'indirizzo della repo, entro le 18:00 del giorno prima dell'orale.

La verifica delle etichette è finita: [com'è andata](../dati/annotazioni/README.md#comè-andata-la-verifica).

## Da decidere insieme

- **`3_record_linkage/vendor/ComEM`** è una copia di [tshu-w/ComEM](https://github.com/tshu-w/ComEM), che al 29/12/2026 non dichiara una licenza. Senza licenza non è chiaro se si possa ridistribuire: conviene sostituire la copia con il link.

## Regola per non pestarsi i piedi

Ognuno lavora nella cartella della propria fase e su un proprio ramo git. Se cambia il formato di un CSV in `dati/`, avvisa gli altri.

## Gli altri homework

L'**HW4** (ricerca di testo nelle notizie di Wikinews) non è incluso: nessuna fase della consegna cerca testo libero. Resta su [IDD-HW4](https://github.com/Alessio-Pecilli/IDD-HW4).
