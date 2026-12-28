# Proposta: colonne comuni e formato dei CSV

Progetto finale di Ingegneria dei Dati, dominio **Film (fino al 2016)**. Bozza del 28/12/2026, da approvare nel gruppo.

**A cosa serve:** se decidiamo ora quali file passa ogni fase alla successiva, possiamo lavorare in parallelo e alla fine i pezzi si incastrano.

## 1. Sorgenti

| Nome nei file | Sorgente | Ruolo |
|---|---|---|
| `kaggle` | The Movies Dataset (`movies_metadata.csv`, `credits.csv`) | dataset pubblico |
| `comingsoon` | schede `comingsoon.it/film/<slug>/<id>/scheda/` | sito 1 |
| `movieplayer` | schede `movieplayer.it/film/<slug>_<id>/` | sito 2 |
| `wikipedia` | dump dell'HW5 | solo arricchimento (fase 4) |

MYmovies e The Numbers sono esclusi: i loro termini vietano l'estrazione automatica.

## 2. Colonne comuni (schema mediato)

| Colonna | Formato | `kaggle` | `comingsoon` | `movieplayer` |
|---|---|---|---|---|
| `titolo_it` | testo | – | Titolo | titolo della scheda |
| `titolo_originale` | testo | `original_title` | Titolo originale | Titolo originale |
| `titolo_en` | testo | `title` | – | Titolo internazionale (raro) |
| `anno` | `AAAA` | da `release_date` | Anno | Anno |
| `data_uscita_it` | `AAAA-MM-GG` | – | Data di uscita | Data di uscita (Italia) |
| `regia` | lista | da `credits.crew` | Regia | Regia |
| `cast` | lista (da Kaggle i primi 10) | da `credits.cast` | Attori | Cast |
| `generi` | lista, in italiano | `genres` | Genere | Genere |
| `paesi` | lista, codici ISO (`US`, `IT`) | `production_countries` | Paese | Paese |
| `durata_min` | intero | `runtime` | Durata | Durata |
| `distribuzione` | testo | – | Distribuzione | Distribuzione |
| `sceneggiatura` | lista | da `credits.crew` | Sceneggiatura | – |
| `musiche` | lista | da `credits.crew` | Musiche | – |
| `produzione` | lista | `production_companies` | Produzione | – |
| `budget_usd` | intero | `budget` | – | Budget |
| `incassi_mondo_usd` | intero | `revenue` | – | Incassi internazionali |

"–" significa che la sorgente non ha il dato, o che non l'abbiamo visto nelle schede controllate.

### Perché tre titoli

*La città incantata* ha titolo italiano "La città incantata", originale giapponese e inglese "Spirited Away". Il dump di Wikipedia è in inglese, quindi **la query dell'HW5 va fatta su `titolo_en`**, non su `titolo_originale`. Per i film americani i due coincidono, per gli altri no.

Attenzione: `title` di Kaggle e "Titolo" di ComingSoon **sembrano** la stessa colonna, ma uno è inglese e l'altro italiano. È un ottimo caso da mostrare nella valutazione dell'allineamento.

## 3. Regole per tutti i CSV

- UTF-8, separatore virgola, prima riga con i nomi delle colonne.
- Valore mancante = cella vuota. Mai `N/D`, `nd`, `null` o `0`.
- Liste separate da `|`, senza spazi intorno: `Azione|Thriller`.
- Ogni record ha un `record_id` nel formato `sorgente:id`, preso dall'id del sito o di Kaggle: `comingsoon:1243`.

## 4. I file, fase per fase

| Fase | File prodotto | Contenuto |
|---|---|---|
| 1. Estrazione | `estratti_comingsoon.csv`, `estratti_movieplayer.csv` | valori **grezzi** con i nomi di colonna **del sito** |
| 2. Allineamento | `mapping_metodi.csv` | mapping trovato da ogni metodo; quello usato è `annotazioni/ann_mapping.csv` |
| 2. Allineamento | `allineati_<sorgente>.csv`, uno per sorgente | colonne del punto 2, valori normalizzati |
| 3. Record linkage | `candidati.csv` | coppie scelte dal blocking |
| 3. Record linkage | `coppie.csv` | coppie accettate, con metodo e punteggio |
| 3. Record linkage | `entita.csv` | quali record sono lo stesso film |
| 3. Record linkage | `integrata.csv` | **la tabella unica**, una riga per film |
| 4. Arricchimento | `integrata_finale.csv` | `integrata.csv` più le colonne da Wikipedia |

### Esempio seguito su un film

I valori dei due siti sono reali, letti il 28/12/2026. La riga di Kaggle e il premio di Wikipedia servono solo da esempio.

**Fase 1**, `estratti_comingsoon.csv` (così com'è sul sito):

```csv
record_id,url,Titolo,Titolo originale,Anno,Regia,Durata
comingsoon:1243,https://www.comingsoon.it/film/le-ali-della-liberta/1243/scheda/,Le Ali della Libertà,The Shawshank Redemption,1994,Frank Darabont,135 min
```

**Fase 2**, `ann_mapping.csv` (prime tre colonne):

```csv
sorgente,colonna_sorgente,colonna_comune
comingsoon,Durata,durata_min
movieplayer,Durata,durata_min
kaggle,runtime,durata_min
kaggle,title,titolo_en
```

**Fase 2**, `allineati_comingsoon.csv` (qui solo alcune colonne):

```csv
record_id,url,titolo_it,titolo_originale,anno,regia,durata_min
comingsoon:1243,https://www.comingsoon.it/film/le-ali-della-liberta/1243/scheda/,Le Ali della Libertà,The Shawshank Redemption,1994,Frank Darabont,135
```

**Fase 3**, `coppie.csv`:

```csv
record_id_a,record_id_b,metodo,punteggio
comingsoon:1243,kaggle:278,concordi,0.965
```

**Fase 3**, `entita.csv`:

```csv
entity_id,record_id
F0001,comingsoon:1243
F0001,movieplayer:299
F0001,kaggle:278
```

**Fase 3**, `integrata.csv`: per ogni colonna comune, **una colonna per sorgente**.

```csv
entity_id,record_id__kaggle,record_id__comingsoon,record_id__movieplayer,titolo_en__kaggle,durata_min__kaggle,durata_min__comingsoon,durata_min__movieplayer
F0001,kaggle:278,comingsoon:1243,movieplayer:299,The Shawshank Redemption,142,135,142
```

**Fase 4**, `integrata_finale.csv` aggiunge in fondo, per ogni tabella usata, i nuovi attributi, con la tabella nel nome della colonna. `colonne_wikipedia.csv` e `join.csv` dicono da quale tabella e riga viene ogni valore:

```csv
entity_id,esito__wikipedia_golden_globe_musica
F01234,vinto
```

### Perché una colonna per sorgente

La consegna vieta la data fusion e chiede la provenienza di ogni valore. Con `durata_min__comingsoon` e `durata_min__movieplayer` i valori diversi restano entrambi e la fonte è già nel nome.

Il piano tecnico proponeva celle come `148 || 142` più una colonna `__prov`: funziona, ma andrebbero spezzate ogni volta che la colonna serve come query.

## 5. Regole di normalizzazione

| Caso | Regola |
|---|---|
| Durata `135 min`, `142 Min` | `135`, `142` |
| Date `10 novembre 2025`, `24 Settembre 2010` | `2025-11-10`, `2010-09-24` |
| Movieplayer con più date | solo quella "(Italia)", ignorando "nuova uscita ITA"; `nd` = vuoto |
| Importi `$ 25.000.000 (stimato)`, `836,8 milioni $` | `25000000`, `836800000` |
| Budget, incassi o durata `0` in Kaggle | vuoto: significa "non noto" |
| "Titolo originale" assente su un sito | si copia `titolo_it`: i siti lo omettono quando è uguale |
| Generi in inglese (Kaggle) | tradotti con una tabellina fissa |

La copia del titolo si fa in **fase 2**: in fase 1 il campo resta vuoto, altrimenti falsa precision e recall dell'estrazione.

## 6. Regole per linkage e join

- **Usare `anno`, non la data di uscita**, per confrontare i film: ComingSoon dà a *Inception* (2010) la data 10 novembre 2025, probabilmente una riedizione. Tollerare ±1 anno.
- Restano anche i film trovati in **una sola** sorgente: le altre colonne sono vuote.
- Al massimo **un record per sorgente** in ogni entità. Se ce ne sono due, si controlla a mano.
- Il join con Wikipedia usa `titolo_en` e, quando la tabella lo riporta, anche l'anno: *Psycho* esiste del 1960 e del 1998. Attenzione: le tabelle degli Oscar possono riportare l'anno della cerimonia.
- Se un film compare in più righe della tabella Wikipedia, i valori si uniscono con `|`, così resta una riga per film.

## 7. Annotazioni a mano

| File | Colonne | Minimo richiesto |
|---|---|---|
| `ann_estrazione.csv` | `record_id,url,colonna,valore_estratto,esito,valore_corretto,annotatore` | 25 pagine per sito |
| `ann_mapping.csv` | `sorgente,colonna_sorgente,colonna_comune,nota,verificato_da` | tutte le colonne |
| `ann_coppie.csv` | `record_id_a,record_id_b,difficile,match_proposto,match,nota,verificato_da,url_a,url_b` | 200 coppie, anche difficili |
| `ann_tabelle.csv` | `query,posizione,tabella,join_sensato,motivo` | 5 query × 10 tabelle |

In `ann_estrazione.csv` i nomi di colonna sono quelli del sito. `esito` è `ok` o `no`; con `no`, `valore_corretto` vuoto significa che il dato non è nella pagina.

## 8. Da decidere insieme

1. Vanno bene le 16 colonne? Se sono troppe, le prime da togliere sono `musiche`, `sceneggiatura` e `distribuzione`.
2. Va bene una colonna per sorgente al posto delle celle `148 || 142` del piano?
3. Chi prepara la lista dei film da cercare? Serve **prima** di scaricare le pagine, così i due siti contengono gli stessi film.

**Fuori dallo schema, di proposito:** voti del pubblico (scale diverse) e premi, che vogliamo aggiungere da Wikipedia in fase 4.
