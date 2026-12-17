# Contributo predittivo dello star flat DECam S12

Si confronta l'inverso del master citato in InstCal con otto ipotesi che aggiungono lo star flat identificato in v530. Sono previste moltiplicazione e divisione per ciascuno dei quattro orientamenti dell'array. La scelta avviene solo sui blocchi centrali d'addestramento. Gli stessi blocchi validi sono usati da tutte le ipotesi e dal master da solo.

I 12 fit selezionano cinque combinazioni di operazione e orientamento. Nessuno raggiunge il miglioramento relativo del 10% fissato nel protocollo, né al centro né a 16–64 pixel dal bordo. Nella fascia di bordo la variazione relativa del P95 rispetto al solo master va da un peggioramento del 4,46% a un miglioramento del 2,53%. Al centro va da un peggioramento dello 0,93% a un miglioramento dello 0,67%. La copertura comune minima è del 97,3% al bordo e del 98,4% al centro.

Il confronto lascia non qualificati orientamento e segno dello star flat attraverso questo stimatore. L'associazione del prodotto alle pose rimane documentata da STARFIL. Il risultato non stabilisce come sia stato applicato lo star flat né se i suoi effetti siano già inclusi nella calibrazione effettiva. Due esecuzioni hanno prodotto lo stesso JSON. Nessuna prova nativa.
