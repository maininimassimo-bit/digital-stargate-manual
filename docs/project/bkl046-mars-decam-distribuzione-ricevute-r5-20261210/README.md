# Distribuzione protetta del dispatcher delle ricevute DECam R5

L'archivio deterministico contiene 80 file e dispone il dispatcher nel percorso che i controlli SCM riconoscono. I quattro servizi leggono il codice protetto. Ogni servizio legge solo il proprio compartimento di richieste e autorizzazioni, e può creare risposte e record di consumo solo nel proprio compartimento. I record di consumo non possono essere eliminati dal firmatario.

Su DSG‑Shared abbiamo riletto i file, verificato con AccessCheck i permessi di tutti e quattro i SID ristretti e caricato il worker dal percorso di replica. Il pacchetto non contiene le chiavi dei servizi. Il dispatcher ha respinto l'avvio dal percorso di replica.

- Archivio `477fc8961fcaed4ad5168084014cdcc8440675c44497bd0e2cb6d299e3d46214`
- Manifest `81c7251e6dd1c94ad2804b929c39524b091a82cc4bdb07611a65a929b7b50c4a`

Va ancora collegata la fonte autenticata dei verdetti alla cartella delle autorizzazioni e collaudato il servizio in Sessione 0.
