# Annotazioni a mano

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

In `annotatore` va il proprio nome.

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

Una cella vuota con esito `ok` non entra in nessuno dei due conti.
