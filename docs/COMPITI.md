# Macro compiti

Situazione al 29/12/2026. I minimi vengono dalla consegna.

| # | Compito | C'è già | Manca |
|---|---|---|---|
| 1 | **Estrazione** | wrapper XPath, test, CSV completi (1026 film ComingSoon, 570 Movieplayer) | verificare 50 pagine (750 celle) |
| 2 | **Allineamento** (HW1) | lettura di Kaggle, 5 metodi confrontati (compreso ReasonAlign), normalizzazione, metriche | verificare 59 colonne |
| 3 | **Record linkage** (HW2) | 2 strategie di blocking, 5 metodi di matching (compreso ComEM), metriche, tabella integrata; secondo esperimento con Gemini | verificare 300 coppie |
| 4 | **Wikipedia** (HW5) | 7 query, 70 tabelle giudicate, join con 6 tabelle, join scartati discussi, metriche, `integrata_finale.csv` | verificare 70 tabelle e 120 abbinamenti |
| 5 | **Consegna** | README, fonti e licenze, bozza di relazione (10 pagine) e slide (29) | aggiornare i numeri dopo le verifiche, rileggere, email al professore |

## Chi verifica che cosa

Si fa tutto con la [pagina di verifica](../verifica/README.md): ognuno sceglie il proprio nome e riceve circa un terzo dei casi di **ogni** fase, così sa spiegare anche il lavoro degli altri.

| Persona | Casi |
|---|---|
| Alessio Pecilli | 196 |
| Alessio Natale Scarpa | 195 |
| Matteo Cerretani | 208 |

Poi, nell'ordine:

1. raccogliere i tre file e lanciare `python verifica/importa.py verifica_*.json`;
2. rilanciare le valutazioni che il programma elenca;
3. aggiornare i numeri in relazione, slide e README, e togliere l'avviso sulle etichette non verificate;
4. rileggere tutti la relazione e provare l'esposizione;
5. mandare al professore l'indirizzo della repo, entro le 18:00 del giorno prima dell'orale.

## Da decidere insieme

- **`3_record_linkage/vendor/ComEM`** è una copia di [tshu-w/ComEM](https://github.com/tshu-w/ComEM), che al 29/12/2026 non dichiara una licenza. Senza licenza non è chiaro se si possa ridistribuire: conviene sostituire la copia con il link.

## Regola per non pestarsi i piedi

Ognuno lavora nella cartella della propria fase e su un proprio ramo git. Se cambia il formato di un CSV in `dati/`, avvisa gli altri.

## Gli altri homework

L'**HW4** (ricerca di testo nelle notizie di Wikinews) non è incluso: nessuna fase della consegna cerca testo libero. Resta su [IDD-HW4](https://github.com/Alessio-Pecilli/IDD-HW4).
