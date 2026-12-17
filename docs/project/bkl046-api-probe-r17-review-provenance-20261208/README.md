# BKL-046 · R17-03 · Verifica delle revisioni prima di admitOnce

Il banco opera su DSG-Shared e compone due descrittori completi da 78 righe con il congelatore R18 R2. Riprende il banco integrato fissato per SHA-256 e usa il launcher persistente, il verificatore reale, il pacchetto congelato e il percorso di ammissione di replica. I pin dei casi negativi riflettono i byte effettivamente presentati. Ciò distingue i rifiuti crittografici e semantici da un errore superficiale di hash del file.

Per ciascuno dei due descrittori, sei casi sono stati respinti all'installazione: RQ firmata da estraneo, riferita a soggetto o operazione diversi, con perimetro comune al posto di quello scientifico, legata ad ARB diversa, oppure accompagnata da un'ARB con esito BLOCKED. Dopo una installazione valida, la sostituzione di RQ è stata respinta all'ingresso di admitOnce. Una volta ripristinati i byte, il medesimo root ha rifiutato il secondo tentativo. Tutti i 14 rifiuti hanno riportato zero figli e nessun attivo. I due controlli con firme effimere e soggetti esatti hanno raggiunto il padre e creato la prenotazione nella replica.

L'entry protetta ha rifiutato una policy di produzione priva di impronta attestata. Il ramo positivo usa la composizione di prova e chiavi effimere ARB/RQ. Il riscontro GitHub su PR #659 conserva il perimetro osservato e il confronto con l'impronta candidata. Il precedente dell'Owner riguarda MARS v12. Alla data del riscontro manca la pubblicazione Owner che lega l'impronta candidata al coordinatore comune BKL-046, BKL-049 e BKL-051. Il testo predisposto rimane disponibile nel dossier della policy candidata. Il banco non emette firme operative e non avvia PixInsight.

Riproduzione su DSG-Shared con i prerequisiti del banco integrato R18 R2 ai percorsi O: fissati nel sorgente, e con il percorso temporaneo di compilazione libero:

    node banco.cjs riscontro-ripetizione.json

Il banco cancella soltanto i processi e le repliche da esso creati. Registro canonico fuori dall'ambito.
