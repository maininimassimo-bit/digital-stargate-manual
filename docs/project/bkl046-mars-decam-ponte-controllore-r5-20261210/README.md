# BKL-046 — Ponte Node per il controllore SCM

Il launcher Node usa un figlio Python vincolato al PID e al FILETIME del processo chiamante. Il figlio mantiene la stessa pipe Win32 per la richiesta di firma e per la consegna al servizio operatore. Il ponte verifica le impronte delle richieste e delle risposte. Un esito fuori ordine, un annullamento o un errore chiudono la sessione del ponte.

Il collaudo ha usato Node e Python effettivi su DSG-Shared, la pipe Windows e messaggi superiori a 100 kB. Gli esiti SCM erano simulati. Resta da qualificare il controllore amministrativo connesso al ponte e ai due servizi reali. Nessuna ammissione canonica e nessun avvio PixInsight.