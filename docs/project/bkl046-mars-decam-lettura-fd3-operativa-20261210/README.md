# BKL-046 MARS DECam · lettura della prenotazione R4 legata a FD3

L'operatore rilegge la prenotazione R4 e l'identità Windows del padre originale una volta raccolto il messaggio FD3. Il lettore verifica PID, FILETIME, sessione, impronte dei record e relazione tra chiamante, custode e padre. L'ingresso operativo usa il percorso canonico e verifica le impronte del runtime e dei quattro sorgenti del lettore.

Il fascicolo precedente conteneva una versione dell'osservatore che non accettava il PID esplicito usato dal collettore. Il nuovo raccordo usa la versione che osserva un padre distinto dal processo di lettura. Su DSG-Shared, tre riletture sono riuscite con il padre originale vivo, usando l'adattatore FD3 installato e R4 in replica. La modifica dell'impronta del record originale è stata respinta senza alterare la prenotazione. Soggetto difforme e mandato di rilascio assente hanno impedito il rilascio nelle rispettive repliche.

Il collaudo ha usato il registro di replica e decisioni di ammissione e rilascio simulate. Il raccordo dovrà essere incluso nel fascicolo operativo. Nessuna ammissione canonica e nessun avvio di PixInsight.
