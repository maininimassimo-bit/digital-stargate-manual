# BKL-046 — Verifica del deployment CAL-9560

La candidata verifica il descrittore ancorato, l’host, il boot, la sessione, le impronte del launcher e dei runtime e la scadenza. Rilegge le due revisioni firmate con chiavi distinte, vincola RQ alla ricevuta ARB e restituisce la chiave pubblica del supervisore solo a verifiche superate.

L’impronta del descrittore deve provenire dal canale di deployment autenticato. Questo pacchetto non installa un ancoraggio, non attesta chiavi di produzione e non avvia il custode. Il servizio installato DSGMarsPjsrIssuer appartiene al percorso MARS e non qualifica il firmatario CAL-9560.

Riproduzione. Concatenare deployment.cjs e test-tail.cjs ed eseguire il file con Node 24. Il test usa tre chiavi effimere e un descrittore di replica.
