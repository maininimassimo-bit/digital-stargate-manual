# BKL-046 · Finestra testimone XDRZ e rilascio R4 in replica

Il collaudo usa due finestre WinForms reali con lo stesso titolo nella sessione interattiva di DSG-Shared. Vengono posizionate fuori dallo schermo, con stile che evita l'attivazione. R4 opera su registri isolati e riconosce l'handle del processo originale. La ricevuta del calcolo Node simulato viene verificata e mantenuta in custodia mentre il testimone mostra richiesta, prenotazione e impronte del piano e della ricevuta.

Il supervisore legge il testo dal controllo figlio appartenente al PID della finestra originale. Rilegge lo stesso testo e la stessa identità prima e dopo l'acquisizione. Nelle due repliche positive ha acquisito una BMP da 860 × 165, inviato una sola chiusura ordinaria all'originale e osservato l'uscita a zero sullo stesso handle. L'altra finestra con lo stesso titolo è rimasta aperta fino alla pulizia della fixture. La replica R4 ha rilasciato la prenotazione dopo l'uscita. I campioni di focus e posizione del cursore coincidono all'inizio e alla fine di entrambe le catture. Il controllo riguarda due istanti.

In entrambe le prove negative, il testo associato a una richiesta diversa è stato respinto prima dell'invio della chiusura. La replica ha conservato la prenotazione e i record canonici sono rimasti identici. Le due serie di esiti concordano. Le schermate, le trascrizioni, le ricevute e le identità effettive sono conservate su H e rileggibili per impronta. Su GitHub sono pubblicati i risultati aggregati e il codice.

La qualifica resta circoscritta a WinForms, custodia, protocollo di chiusura e calcolo simulato in Node. Servono ancora il soggetto operativo revisionato, l'ammissione R4 e la verifica sulla finestra originale di PixInsight build 1719.

Per riprodurre, usare collauda.py con una directory di prova su O, il coordinatore installato, Node verificato, la radice dell'archivio H e il percorso di un file di esito nuovo.

[Replica R4 e custodia della ricevuta](../BKL046-Orion-XDRZ-DQ-R4-replica-20261204/README.md)
