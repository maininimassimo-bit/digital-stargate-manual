# BKL-046 MARS DECam — pacchetto del servizio e del ponte

La richiesta di servizio V2 lega la firma di deployment al dispatcher e al manifest del ponte interattivo, oltre al runtime e al padre scientifico. Un mandato V1, oppure una richiesta firmata con una delle nuove impronte difformi, viene respinto.

Il ponte riceve il PID del servizio già verificato da SCM e attende per un massimo di 12 secondi soltanto se Windows rifiuta ancora l'apertura del processo. Ricontrolla SCM a ogni tentativo. Quando l'handle è disponibile verifica Sessione 0, PID, istante di creazione e binario prima di consentire scambi firmati. L'attesa precede il primo messaggio sul canale dei mandati.

I riscontri allegati documentano la rilettura di 32 file del runtime, le richieste firmate con chiavi di prova, l'attesa simulata prima dell'apertura e la pipe effettiva tra processi interattivi. Il manifest di installazione identifica i byte per la revisione. Restano da qualificare il servizio effettivo in Sessione 0 e l'integrazione con l'avvio del launcher. Nessun servizio operativo o PixInsight è stato avviato.
