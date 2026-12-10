# BKL-046 DECam V4. Lettura R4 dal broker

Il broker operativo usa lo stesso lettore R4 per entrambe le richieste di autorizzazione. Il lettore collega la richiesta al riscontro FD3 e mantiene aperti gli handle originali di chiamante, custode e padre. A ogni uso verifica i record, le impronte del coordinatore e la continuità dei processi. Un errore invalida la lettura per il resto della sessione.

Il punto di ingresso `serve_with_canonical_lease` apre soltanto il registro canonico e impedisce al chiamante di sostituirne il lettore. L’apertura avviene solo dopo i controlli del servizio. Il chiamante protetto deve fornire il riscontro FD3, PID e FILETIME osservati del chiamante originale e le funzioni che leggono il materiale approvato e la prova dell’osservatore.

Il collaudo su DSG-Shared ha usato il codice R4 installato, tre processi effettivi e un registro in replica. Ha verificato il rifiuto di una richiesta diversa, di un FILETIME errato, di un record modificato e di un padre terminato. L’ingresso canonico ha rifiutato il token ordinario. La prova non ha chiesto ammissione canonica e non ha avviato PixInsight.
