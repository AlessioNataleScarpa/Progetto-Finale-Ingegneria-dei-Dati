# Fase 4: ricerca di tabelle e arricchimento (HW5)

**Problema:** Wikipedia ha tabelle con notizie sui film che le nostre sorgenti non hanno (premi, incassi, formato 3D). Bisogna trovarle e unirle senza mischiare film diversi.

| Passo | Comando | Scrive in `dati/4_finali/` |
|---|---|---|
| 1. Ricerca | `python 4_arricchimento/cerca.py` | `ricerca.csv`, `ricerca_tempi.csv` |
| 2. Lettura dal dump | `python 4_arricchimento/leggi_tabelle.py` | `tabelle_wikipedia.jsonl` (59 tabelle) |
| 3. Join | `python 4_arricchimento/arricchisci.py` | `integrata_finale.csv`, `join.csv`, `join_scartati.csv`, `colonne_wikipedia.csv` |
| 4. Valutazione | `python 4_arricchimento/valuta_arricchimento.py` | `valutazione_ricerca.csv`, `valutazione_join.csv`, `valutazione_filtro.csv` |

I passi 1 e 2 chiedono Java, l'indice e il dump. I passi 3 e 4 **no**: usano i file già nella repo.

## 1. Ricerca: quali tabelle hanno i nostri stessi valori

Ogni query è una colonna della tabella integrata. L'indice invertito dice, per ogni valore, in quali colonne di Wikipedia compare; si tengono le 10 tabelle con più valori in comune.

| Query | Valori | Join sensati nelle prime 10 | Valori che stanno in un film solo |
|---|---|---|---|
| titolo inglese | 962 | 9 | 98% |
| titolo inglese, solo animazione | 84 | 9 | 100% |
| titolo italiano | 895 | 9 | 100% |
| titolo originale, film italiani | 1.375 | 10 | 100% |
| regia | 613 | 0 | 66% |
| musiche | 332 | 0 | 63% |
| anno | 58 | 0 | 0% |

Le query usano i film presenti in almeno due sorgenti; quella sui film italiani li usa tutti.

**Criterio:** il join è sensato se la riga di Wikipedia che si unisce a un film parla **di quel film**.

**La lingua conta:** dei titoli italiani solo 355 su 895 esistono nel dump, che è in inglese; di quelli inglesi 915 su 962.

**Efficienza:** MergeOpt e MergeList danno la stessa classifica. MergeOpt legge dal 7% al 36% di voci in meno, ma è più veloce solo in 2 query su 7: entrambi finiscono in meno di 30 millisecondi (misurati chiedendo 50 colonne, per averne 10 di tabelle diverse).

## 2. Tabelle scartate perché il join è solo sintattico

| Query | Tabella | Perché no |
|---|---|---|
| anno | *Norway in the Eurovision Song Contest* | 58 valori su 58 in comune, ma sono solo numeri: parla di canzoni |
| regia | *List of thriller films of the 1990s* | le persone sono le stesse, ma ogni riga è un **altro** loro film |
| musiche | *Saturn Award for Best Music* | come sopra: il premio è per un altro film |
| titolo | *Done In 60 Seconds Award* | il titolo è giusto, ma anno e paese sono del cortometraggio amatoriale che lo rifà |
| animazione | *List of animated feature films awards* | ogni riga è un anno: nelle altre colonne ci sono altri film |

**Più valori in comune non vuol dire join migliore:** la query con la sovrapposizione perfetta è la peggiore.

### Si può scartarle in automatico?

| Filtro | Precision | Recall | F1 |
|---|---|---|---|
| nessuno | 0,529 | 1,000 | 0,692 |
| LLM locale, sì o no su ogni tabella | 0,545 | 0,973 | 0,699 |
| **colonna chiave:** almeno il 90% dei valori sta in un film solo | 0,925 | 1,000 | 0,961 |
| LLM guidato: prima la colonna chiave, poi il modello sulle tabelle rimaste | 0,923 | 0,973 | 0,947 |

Il modello piccolo dice quasi sempre sì, anche all'Eurovision. Funziona invece una regola sulle chiavi: se la colonna non identifica un film, unirla porta righe di altri film. La soglia però è stata scelta dopo aver visto i risultati e giudica 7 query, non 70 tabelle indipendenti.

**LLM guidato:** il vincolo toglie 30 tabelle, poi il modello giudica le 40 rimaste. Va molto meglio che da solo (0,947 contro 0,699), ma non migliora la regola: scarta una tabella sola, quella dei Golden Globe per la colonna sonora, che era buona, e accetta le 3 sbagliate (*Done In 60 Seconds Award* due volte e *List of animated feature films awards*). Una tabella di differenza è poco per dire quale dei due è migliore. Nella pipeline resta la regola. Questa prova è stata aggiunta dopo aver visto gli altri risultati.

## 3. Join: sei tabelle

| Tabella | Film arricchiti | Nuovi attributi |
|---|---|---|
| Golden Globe per la colonna sonora | 274 | compositore, vinto o candidato |
| Oscar al miglior film | 56 | cerimonia, chi l'ha consegnato |
| Film di supereroi americani | 152 | editore del fumetto, incassi mondiali |
| David di Donatello al miglior film | 64 | titolo inglese |
| Film in 3D | 348 | tecnica di ripresa, formato |
| Film animati al computer | 155 | studio, paese |

In tutto 909 film arricchiti e 11 colonne nuove. Altri 6 film si uniscono alla tabella dei film 3D, ma lì le loro celle sono vuote: non sono contati. La tabella finale ha 40.165 film e 54 colonne.

**Il titolo uguale non basta.** *Titanic* esiste del 1996 e del 1997. La riga si unisce solo se c'è una conferma:

1. l'**anno**, con uno scarto massimo di 1 (preso anche dalla pagina collegata: `Hamlet_(1996_film)`);
2. se l'anno manca, la **regia**, tollerando i refusi ("Sydeny Sibilia");
3. se mancano tutti e due, il titolo deve essere di **un solo film** nella tabella integrata.

Tra due film si preferisce quello con l'anno esatto; a parità non si sceglie.

| Regola | Precision | Recall | F1 |
|---|---|---|---|
| solo titolo | 0,794 | 1,000 | 0,885 |
| **titolo e conferma** | 1,000 | 0,991 | 0,996 |

Valori stimati su 120 abbinamenti (60 uniti e 60 scartati, a caso). La recall è rispetto agli abbinamenti con lo stesso titolo: un film scritto in modo diverso non viene trovato da nessuna delle due regole.

**Errori rimasti:** *Caos calmo* è scartato perché Wikipedia mette il produttore al posto del regista; *Il re leone* perché la tabella dei film 3D non ha l'anno e i film con quel titolo sono più d'uno.

**Controllo indipendente:** gli incassi presi da Wikipedia coincidono con quelli di Kaggle entro il 5% in 91 film su 105.

## Provenienza e niente fusione

Ogni colonna nuova si chiama `attributo__wikipedia_tabella`. `colonne_wikipedia.csv` dice da quale tabella e colonna viene, `join.csv` da quale riga e perché è stata unita. Gli incassi di Wikipedia stanno **accanto** a quelli di Kaggle e Movieplayer, non li sostituiscono.

## Limiti da dichiarare

- I giudizi su 70 tabelle e 120 abbinamenti sono stati proposti da un LLM (Claude) e poi controllati a mano. Su 6 tabelle il primo controllo era diverso: con quel giudizio i join sensati sarebbero 31 invece di 37 e la F1 del filtro 0,873 invece di 0,961 ([dettagli](../dati/annotazioni/README.md#comè-andata-la-verifica)).
- Il dump è del 2016-2017: i film più recenti non ci sono.
- Gli Oscar prima del 1959 non trovano il film, perché dal CSV Kaggle si prendono solo i film dal 1959 in poi.

**Costo dell'LLM:** 70 chiamate a `qwen3.5:4b` in locale, 14.300 token in ingresso e 4.902 in uscita, 197 secondi, 0 euro.

## Il motore: `jts/`

È l'HW5, importato da [IDD-5](https://github.com/Alessio-Pecilli/IDD-5) (commit `6586adf`). Servono JDK 21 o successivo e Maven 3.9.

Dalla cartella principale del progetto, su Windows:

```powershell
mvn -f 4_arricchimento/jts/pom.xml package
.\4_arricchimento\jts\scripts\download-dataset.ps1 dati/esterni
.\4_arricchimento\jts\scripts\jts.ps1 index --data dati/esterni/tables.tar.gz --index dati/esterni/indice_wikipedia --normalizer enhanced --threads 4 --merge
```

Il dump pesa circa 1 GB e l'indice circa 670 MB: restano in locale.

Con Java 25 i test stampano errori di JaCoCo ("Unsupported class file major version 69"): riguardano solo la misura della copertura, i test passano.
