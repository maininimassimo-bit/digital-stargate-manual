# BKL-046 DECam V4. Pacchetto SCM con il lettore di chiusura

L’archivio runtime contiene 30 moduli verificati. Il manifest mantiene la provenienza di ogni file e 22 riferimenti installati su DSG-Shared. L’ingresso include il lettore di chiusura vincolato al permesso di avvio e alla prova firmata dell’osservatore.

Il dispatcher è predisposto per il servizio Windows `DSGDecamV4Operator` nel percorso protetto `C:\ProgramData\DSG-DECam-V4\operativo-r2`. Richiede il token ristretto in sessione 0. I due argomenti sono gli SHA-256 di `requests/job.json` e `requests/handoff.json`. Il mandato firmato vincola anche il passaggio di consegne, la prenotazione R4 e l’impronta dell’acquisizione. Il dispatcher rilegge i file, attende il broker per le due richieste in ordine e termina dopo le conferme. Il rilascio resta responsabilità del padre originale e del coordinatore.

L’estrazione in una directory nuova ha caricato il runtime aggiornato. Le prove hanno respinto il runtime precedente, un passaggio di consegne alterato, il token ordinario, un modulo modificato e una conferma fuori ordine. Il fascicolo resta da revisionare e da qualificare sotto il SID reale in sessione 0. Il collaudo non ha installato, configurato o avviato il servizio e non ha richiesto l’ammissione R4.
