# BKL-046 MARS/ZTF — autorità associata al descrittore v9

Il descrittore vincola soggetto scientifico, ingresso PJSR, dossier, piano statico e impronte del coordinatore e di PixInsight. L'autorità controlla il suo SHA-256 prima di verificare le ricevute. La verifica del mandato confronta le impronte del descrittore, del launcher, di PixInsight, del manifest R4 e delle evidenze. Il controllo si applica alla singola operazione Orion–M20.

Il banco esegue 21 casi in una directory temporanea, con chiavi Ed25519 effimere. Respinge il descrittore alterato e il soggetto precedente della stessa operazione anche quando le ricevute sono firmate dalle chiavi ARB e RQ del banco. Nel secondo caso verifica anche che la directory del registro di consumo sia rimasta vuota. I casi preesistenti di riuso, sostituzione del frame, interruzione della rilettura e uscita di un altro processo restano coperti.

Fase di integrazione offline. Restano da qualificare il servizio SCM, integrare l'autorità nel launcher scientifico completo e ottenere le approvazioni indipendenti e l'ammissione R4 per quel launcher. Nessun avvio PixInsight o esito scientifico.
