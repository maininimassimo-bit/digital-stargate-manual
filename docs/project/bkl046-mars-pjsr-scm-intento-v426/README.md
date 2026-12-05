# BKL-046 — Blocco amministrativo e intento della transizione v426

Il candidato richiede una directory amministrativa separata dall'albero che verrà sostituito. Verifica proprietario, DACL protetta e identità della directory. Apre il file di blocco esistente senza condivisione e tiene lo stesso handle per tutta la transizione. L'intento fissa tentativo, BootId, identità del contenitore, vecchi e nuovi pin di configurazione e manifest, ricevuta della sonda e impronta R4. Viene scritto e sincronizzato con creazione esclusiva prima di qualsiasi modifica prevista. Il file già presente impedisce una nuova transizione.

Con processi distinti su DSG-Shared, la seconda apertura ha restituito Win32 32. Dopo l'uscita forzata del solo testimone, il blocco è tornato disponibile e l'intento è rimasto leggibile. Una seconda creazione e la rilettura sotto un BootId diverso sono state respinte. Il collaudo ha usato file NTFS isolati, con DACL amministrativa qualificata solo tramite modello. Le due repliche sono identiche.

La procedura non tenta recuperi o rimozioni automatiche. Il blocco coordina gli esecutori che adottano questo contratto. Resta la qualificazione della cartella amministrativa effettiva, dell'integrazione con l'adattatore SCM e del recupero dopo errori. Nessun servizio reale o record R4 modificato. Nessuna ammissione o esecuzione PixInsight.
