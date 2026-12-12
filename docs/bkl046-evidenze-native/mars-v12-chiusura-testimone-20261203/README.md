# BKL-046 · Collaudo della chiusura ordinaria per il recupero MARS v12

La funzione candidata trattiene l'handle del processo, riconferma finestra e tempo di creazione, verifica il guard e scrive un intento monouso. Ricontrolla identità e guard prima del solo comando ordinario di chiusura. Un esito incerto o il riuso dell'intento impediscono un nuovo comando automatico. Il codice non riconcilia la prenotazione.

Il collaudo su DSG-Shared ha chiuso un testimone Qt con una sola richiesta e codice zero sullo stesso handle. Ha respinto identità errata, guard negativo, richiesta duplicata e uscita 37. I primi tentativi dei testimoni non esponevano la finestra al processo osservatore. La versione collaudata espone esplicitamente la propria finestra Qt e limita la durata dei testimoni.

La funzione non è stata chiamata sull'istanza PixInsight. Il registro canonico e il PID 12004 sono rimasti intatti. L'eventuale intervento reale richiede revisione della procedura completa, verifica della finestra e applicazione vincolata alla prenotazione fe07f35f-ab77-430a-87b7-a529f2187768.
