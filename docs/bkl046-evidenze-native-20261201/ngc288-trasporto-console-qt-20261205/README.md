# NGC288 · Trasporto del risultato completo nella console Qt

Su DSG-Shared, nella sessione interattiva 2, il lettore UI Automation già archiviato ha riletto integralmente il marcatore di 3.329 byte prodotto dal modulo NGC288 con un lettore FITS simulato. Il controllo Qt in sola lettura ha restituito anche il preambolo di prova, per un totale di 3.345 byte. Il confronto verifica i byte dopo la normalizzazione delle terminazioni CRLF. Un secondo testimone con testo oltre il limite di 4.096 caratteri è stato respinto esplicitamente.

Il confronto consente di riusare il meccanismo TextPattern nel prossimo collaudo del supervisore. La console reale di PixInsight, il suo preambolo e il binding del processo padre alla prenotazione richiedono ancora verifica. PixInsight non è stato avviato e non è stata richiesta l’ammissione R4.
