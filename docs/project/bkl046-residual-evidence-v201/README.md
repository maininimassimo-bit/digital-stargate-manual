# BKL-046 · Boot R4 prima della creazione dell'helper

Il supervisore lega e mantiene gli handle di operatore, custode, padre e processo scientifico prima di pubblicare la risposta di boot. Aggiunge l'helper solo dopo averne osservato PID, parentela e creazione. Rilegge i record ancorati inizialmente e conserva lo stesso handle fino all'uscita a zero.

In due prove con R4 installato e registro isolato, boot e prima verifica del processo sono terminati prima che la finestra testimone avviasse Node. Sono seguite la consegna, la scrittura e rilettura delle sentinelle, la chiusura della finestra e l'uscita del padre prima del rilascio. I tre percorsi avversi hanno trattenuto la prenotazione.

Il client dello scambio è il banco di prova. La ricevuta terminale è sintetica. Restano il collegamento del sorgente PJSR allo stesso scambio, la revisione indipendente e l'ammissione. Nessuna esecuzione PixInsight.
