# BKL-046 — Deposito numerico del testimone grafico CAL-9560

Il processo WinForms originale ha depositato il binding e il sigillo per il proprio PID e FILETIME, ha mostrato il marcatore risultante nella console e si è chiuso con codice zero dallo stesso handle. Il verificatore ha congelato i tre prodotti in uno ZIP coerente con il marcatore acquisito. Alla rilettura di un sigillo alterato il supervisore ha trattenuto il caso senza inviare la chiusura.

Il testimone ha riutilizzato i valori numerici di v785 e li ha depositati sotto un nuovo binding. Il registro e l’ammissione erano simulati. La prova non attesta un nuovo calcolo, il provider Qt, una firma di produzione o un avvio PixInsight.

Riproduzione su DSG-Shared. Copiare gli input di v782 verificandone pins.json, usare testimone.ps1 di questa cartella e aggiungere freeze_outputs.py di v785. Eseguire replay.py con la cartella degli input, una nuova cartella di uscita vuota e numerical.zip di v785.
