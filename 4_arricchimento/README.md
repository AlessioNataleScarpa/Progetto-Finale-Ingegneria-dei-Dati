# Fase 4: ricerca di tabelle e arricchimento (HW5)

- **Legge:** `dati/3_integrati/integrata.csv` e il dump di Wikipedia in `dati/esterni/`
- **Scrive:** `dati/4_finali/integrata_finale.csv`
- **Valutazione:** almeno 5 query, prime 10 tabelle giudicate a mano in `dati/annotazioni/ann_tabelle.csv`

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

## Una query

`--col` conta le colonne da 0. Va usato lo stesso `--normalizer` dell'indice.

```powershell
.\4_arricchimento\jts\scripts\jts.ps1 search --index dati/esterni/indice_wikipedia --csv dati/3_integrati/integrata.csv --col 4 --normalizer enhanced --algo mergeopt --tie-break size --same-type --k 10
```

La colonna da usare per i film è `titolo_en__kaggle`: il dump è in inglese. Le celle con più valori (`A|B`) vanno divise prima della ricerca.

## Da fare

Il motore restituisce **quali** colonne hanno più valori in comune, non le tabelle. Mancano:

1. la lettura delle tabelle scelte dal dump;
2. il giudizio a mano sulle prime 10 per ogni query;
3. il join con almeno 2 tabelle, con la provenienza;
4. la discussione dei join scartati.
