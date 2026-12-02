# BKL-046 — Contratto di transizione SCM v424

La transizione candidata parte dalla sonda spenta, con configurazione, manifest e ricevuta verificati. Verifica prima il carico predisposto e registra l'intento. Disabilita il servizio e rilegge lo stato prima di rinominare l'albero, cambiare la configurazione e verificare i file installati. Torna a Demand solo dopo il riscontro completo e con servizio ancora fermo. L'operazione non include un avvio.

Il collaudo ha usato rinomine NTFS reali in una directory di prova. I comandi SCM erano simulati. La sonda precedente resta conservata nel percorso ritirato. Con ricevuta o carico iniziale non validi non viene eseguita alcuna mutazione. L'interruzione tra le rinomine, la perdita di una risposta, la rilettura ACL errata e una partenza concorrente mantengono il flag Disabled. Il test non arresta il processo avviato in concorrenza. Una configurazione sconosciuta produce UNCONFIRMED e non viene reinterpretata o ripristinata automaticamente.

Le due repliche sono identiche. Il contratto non include un adattatore SCM di produzione. Restano da qualificare la custodia amministrativa dell'intento, il blocco della transizione e l'adattatore elevato con i pin del pacchetto aggiornato. Nessun servizio reale modificato, nessuna ammissione R4 e nessuna esecuzione PixInsight.
