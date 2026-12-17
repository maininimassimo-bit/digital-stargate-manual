# BKL-046 MARS DECam · lettura di R4 dal servizio ristretto

Su DSG-Shared un servizio temporaneo ha letto direttamente da K: il CURRENT canonico, il manifest, il coordinatore e l'adattatore FD3. Il servizio era in sessione 0 con il SID virtuale previsto e un token ristretto. Ha verificato le quattro impronte e i metadati del file di blocco. Le riletture prima e dopo lo scambio Win32 con l'osservatore interattivo coincidevano.

Il registro risultava privo di prenotazione attiva. Il test non ha acquisito il blocco, scritto nel registro o richiesto ammissione. Il servizio temporaneo è stato rimosso e una rilettura separata ha confermato le impronte e la rimozione. PixInsight è rimasto chiuso.

Il risultato qualifica la lettura del pacchetto canonico da un token SCM ristretto. Rimane da verificare la lettura dei record e degli handle di una prenotazione viva da parte del firmatario operativo.
