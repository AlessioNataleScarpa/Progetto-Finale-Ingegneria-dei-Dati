# Verifica a mano delle etichette

Le etichette in `dati/annotazioni` sono state proposte da un LLM (Claude). Qui una persona le controlla.

## Per chi controlla

1. Apri `verifica.html` con Chrome, Edge o Firefox (doppio clic: non serve installare nulla).
2. Scegli il tuo nome: ti tocca circa un terzo dei casi di ogni fase.
3. Rispondi. In coppie, tabelle e abbinamenti la proposta di Claude resta nascosta: compare solo se la tua risposta è diversa, e decidi tu. Nelle pagine vedi il valore letto dal programma, nelle colonne la proposta è già selezionata.
4. Alla fine premi **Scarica le mie risposte** e manda il file `verifica_….json` ad Alessio Pecilli.

Le risposte restano salvate nel browser, su quel computer. Per spostarti su un altro, scarica il file e ricaricalo da **Riprendi da un file scaricato**.

## Per chi raccoglie i file

```
python verifica/importa.py verifica_*.json
```

Il programma controlla i file, scrive le risposte e i nomi nei CSV, elenca i casi in cui la persona ha cambiato la proposta e dice quali valutazioni rilanciare. Se due persone hanno risposto in modo diverso allo stesso caso, si ferma senza scrivere nulla.

`crea_pagina.py` rigenera la pagina da `modello.html` e dai CSV: serve solo se cambiano i casi da controllare.
