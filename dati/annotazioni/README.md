# Annotazioni a mano

**Il modo più comodo per controllarle è la [pagina di verifica](../../verifica/README.md)**: si clicca e i CSV si compilano da soli. Qui sotto ci sono le regole di giudizio, per chi vuole lavorare sui CSV.

## Com'è andata la verifica

Le etichette sono state proposte da un LLM (Claude) e controllate tutte a mano, un terzo a testa: 599 casi (50 pagine, 59 colonne, 300 coppie, 70 tabelle, 120 abbinamenti). Di questi, 41 sono stati visti da due persone, sempre d'accordo. 590 proposte sono state confermate. Sulle altre 9 chi controllava non era d'accordo; il caso è stato ridiscusso e la decisione finale, registrata a nome di Alessio Pecilli, è stata quella proposta.

| Caso | Prima risposta | Decisione | Perché |
|---|---|---|---|
| Kaggle `release_date` | `data_uscita_it` (Cerretani) | `anno` | è la prima uscita nel mondo, non in Italia |
| *Il drago si scatena*, Data di uscita | 1972 (Cerretani) | vuota | nella pagina c'è solo Anno: 1972 |
| *Il Re Leone* nell'elenco dei film in 3D | altro film (Scarpa) | stesso film | una riedizione è lo stesso film |
| 6 tabelle: `titolo_animazione` 7, `titolo_italiano` 3, 6 e 9, `originale_italiani` 5 e 8 | join non sensato (Scarpa) | sensato | ogni riga parla di quel film |

Le 6 tabelle sono il giudizio meno sicuro. Con la prima risposta i join sensati sarebbero 31 invece di 37 e la F1 del filtro 0,873 invece di 0,961.

## `ann_estrazione.csv`: è giusto quello che ha letto il wrapper?

50 pagine (25 per sito, scelte a caso con seed 42), 15 campi per pagina: 750 celle. Sono escluse le pagine guardate mentre si scriveva il wrapper.

Per ogni riga si apre `url`, si cerca il campo `colonna` **nella pagina** e si compila:

| Caso | `esito` | `valore_corretto` |
|---|---|---|
| Il valore estratto è uguale alla pagina | `ok` | vuoto |
| La cella è vuota e nella pagina il campo non c'è | `ok` | vuoto |
| Il valore è sbagliato o incompleto | `no` | quello della pagina |
| La cella è vuota ma nella pagina il campo c'è | `no` | quello della pagina |
| C'è un valore ma nella pagina il campo non c'è | `no` | vuoto |

`annotatore` è il nome di chi ha controllato la riga.

**Regole**

- Guardare **prima la pagina, poi la cella**: è facile dire `ok` per abitudine.
- Conta cosa scrive il sito, non se è vero: se il sito sbaglia l'anno, l'estrazione è comunque giusta.
- Le liste usano `|` al posto delle virgole: non è un errore.
- Movieplayer: `Titolo internazionale` manca quasi sempre; chi dirige non va contato nel `Cast`.
- Se la pagina online è cambiata rispetto a quella scaricata, segnalarlo a chi ha i file HTML.

**Come aprirlo:** in Google Fogli, File > Importa, separatore virgola, **senza** convertire testo in numeri e date. Alla fine si esporta in CSV con lo stesso nome.

## Come si calcolano precision e recall

Per ogni colonna:

- **corretti:** valore presente ed `ok`;
- **precision:** corretti / celle in cui il wrapper ha estratto un valore;
- **recall:** corretti / celle in cui la pagina ha il campo.

Una cella vuota con esito `ok` non entra in nessuno dei due conti. Il calcolo lo fa `python 1_estrazione/valuta_estrazione.py`, anche con il file compilato a metà.

## `ann_mapping.csv`: ogni colonna è finita al posto giusto?

59 righe, una per colonna di ogni sorgente. `colonna_comune` è la risposta proposta da un LLM (Claude), vuota se la colonna non ha corrispondenza. Chi controlla la corregge se serve e scrive il proprio nome in `verificato_da`.

## `ann_coppie.csv`: sono lo stesso film?

300 coppie, 180 difficili. `match_proposto` (1 = stesso film, 0 = film diversi) viene da un LLM (Claude). Per ogni riga si aprono `url_a` e `url_b`, si scrive la propria risposta in `match` e il proprio nome in `verificato_da`.

- Coprite `match_proposto` mentre decidete: altrimenti si finisce per copiarlo.
- Remake, seguiti e parti diverse di una saga sono film **diversi**.
- Riedizioni e versioni di durata diversa dello stesso film sono lo **stesso** film.
- Cominciate dalle righe con una `nota`: sono quelle con più dubbi.

Le coppie sono state scelte con `3_record_linkage/campione_coppie.py`.

## `ann_tabelle.csv`: questa tabella di Wikipedia si può unire ai film?

70 righe: 7 query, prime 10 tabelle. Si guardano `altre_colonne`, `righe_di_esempio` e, se serve, `url`; in `sensato` va 1 o 0 e in `verificato_da` il proprio nome. `sensato_proposto` e `motivo` vengono da un LLM (Claude).

- 1 se la riga di Wikipedia che si unisce a un film parla **di quel film**.
- 0 se ha solo gli stessi numeri, o le stesse persone in altri film.
- La pagina online può essere cambiata rispetto al dump: vale il dump.

## `ann_join.csv`: la riga è finita sul film giusto?

120 abbinamenti con lo stesso titolo, 60 uniti e 60 scartati dal programma (`unito`). In `corretto` va 1 se la riga di Wikipedia e il film sono la stessa opera, altrimenti 0. `corretto_proposto` viene da un LLM (Claude). Sono scelti da `4_arricchimento/campione_join.py`.
