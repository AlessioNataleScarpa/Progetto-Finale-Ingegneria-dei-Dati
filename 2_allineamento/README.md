# Fase 2: allineamento degli schemi (HW1, ReasonAlign)

**Problema:** `Durata`, `runtime` e `durata_min` sono la stessa cosa con tre nomi. Bisogna decidere quale colonna di ogni sorgente va in quale colonna comune.

| Passo | Comando | Scrive |
|---|---|---|
| 0. Kaggle | `python 1_estrazione/leggi_kaggle.py` | `dati/1_estratti/estratti_kaggle.csv` (31 MB, non è nella repo) |
| 1. Mapping automatico | `python 2_allineamento/allinea.py` | `dati/2_allineati/mapping_metodi.csv` |
| 2. Valutazione | `python 2_allineamento/valuta_allineamento.py` | `dati/2_allineati/valutazione.csv` |
| 3. Valori | `python 2_allineamento/normalizza.py` | `dati/2_allineati/allineati_<sorgente>.csv` |

Le risposte del modello sono in `dati/llm/chiamate.jsonl`: chi rilancia i passi **non** ha bisogno di installarlo.

## Come funziona

1. **Schema mediato** ([schema_mediato.csv](schema_mediato.csv)): 16 colonne, ognuna con descrizione, tipo ammesso ed esempi scritti a mano.
2. **Indizi:** per ogni colonna si guarda il nome e 8 valori. Il metodo semplice confronta nomi e valori; il modello descrive la colonna e propone fino a 3 attributi.
3. **Decisione con i vincoli:** il modello non decide. Un risolutore cerca, su tutte le colonne insieme, la soluzione con più indizi che rispetta tre regole:
   - **cardinalità:** in una sorgente, un attributo ha una sola colonna;
   - **compatibilità:** tipo, valuta e ordine di grandezza (un voto medio di 6 non è una durata);
   - **equivalenza:** colonne con lo stesso nome e tipo in sorgenti diverse hanno lo stesso significato.

**Esempio:** per la colonna `popularity` il modello propone "incassi mondiali" con confidenza 0,85. La mediana dei valori è 1,2: non sono dollari, il vincolo la scarta.

**Differenze dal paper:** i concetti sono fissati dallo schema mediato, non emergono dai dati; quindi non serve far inventare i nomi al modello.

## Risultati

59 colonne, 39 delle quali hanno una corrispondenza.

| Metodo | Precision | Recall | F1 | Violazioni dei vincoli |
|---|---|---|---|---|
| semplice | 0,786 | 0,846 | 0,815 | 9 |
| semplice + vincoli | 0,944 | 0,872 | 0,907 | 0 |
| LLM da solo | 0,881 | 0,949 | 0,914 | 8 |
| **ReasonAlign** (LLM + vincoli) | **1,000** | 0,923 | 0,960 | 0 |
| ReasonAlign misto | 0,974 | 0,974 | 0,974 | 0 |

- **I vincoli contano quanto il modello:** da soli portano il metodo semplice quasi al livello dell'LLM.
- **Gli errori di ReasonAlign vengono dall'equivalenza:** il modello non riconosce "Titolo originale" di ComingSoon e il vincolo trascina con sé quello di Movieplayer, che era giusto.
- **Il misto** usa anche nomi e valori. È stato aggiunto **dopo** aver visto quegli errori, quindi il suo F1 è ottimista. Il suo unico errore è `release_date` di Kaggle, scambiata per la data di uscita italiana.

**Limiti:** il riferimento ([ann_mapping.csv](../dati/annotazioni/ann_mapping.csv)) è stato proposto da un LLM (Claude) e **va ancora verificato da una persona**. Con 39 corrispondenze, un errore sposta la recall di 0,026: le differenze piccole non significano molto.

**Costo:** `qwen3.5:4b` in locale, 59 chiamate da circa 4 secondi, 0 euro. Vettori con `embeddinggemma`.

## Normalizzazione

Si applica il mapping **di riferimento**, non quello automatico: così un errore dell'allineamento viene misurato ma non rovina le fasi dopo.

Valori che diventano vuoti: `0` in Kaggle (significa "non noto"), date `nd`, 16 budget di Movieplayer in valute diverse dal dollaro. Paesi e generi si traducono con [valori_comuni.csv](valori_comuni.csv).

**Titolo originale mancante sui siti:** si copia quello italiano. Controllato sui film trovati anche in Kaggle: coincide in 488 casi su 500.

## Rifare le chiamate al modello

Serve [Ollama](https://ollama.com) con `ollama pull qwen3.5:4b` e `ollama pull embeddinggemma`. Si cancella `dati/llm/chiamate.jsonl` e si rilancia il passo 1.
