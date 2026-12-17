# BKL-046 · Collegamento fra supervisore e provider della console

Il padre Python verifica l'interprete e i due moduli Node prima di inviare la richiesta. I processi usano file esclusivi e marcatori d'impronta. Le chiavi del proprietario e del provider sono distinte. La risposta firmata deve appartenere alla stessa richiesta e arrivare entro la scadenza.

Due prove con processi Python e Node distinti e provider simulato hanno accettato lo scambio valido, respinto una risposta firmata ma vecchia e bloccato la ripetizione. Le chiavi di prova non fanno parte dell'archivio. Restano l'iscrizione effettiva e la lettura dal provider interattivo. Nessuna ammissione o esecuzione PixInsight.
