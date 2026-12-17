# BKL-046 | Collaudo integrato del recupero MARS v12

Su DSG‑Shared, la chiusura ordinaria di un testimone Qt ha prodotto una ricevuta di uscita a zero sullo stesso handle. Il collegamento di replica verifica lo SHA-256 della ricevuta e la corrispondenza di PID, FILETIME, finestra e intento prima di presentare la prova al verificatore di disposizione già collaudato. I controlli con hash diverso e con PID diverso hanno lasciato il record attivo nella replica.

Con la ricevuta esatta, la replica ha archiviato il record attivo e ha conservato i byte e le identità NTFS dei tre originali copiati. Un secondo passaggio ha restituito la medesima impronta della disposizione. La procedura non ha emesso un rilascio ordinario.

Il collaudo accetta soltanto un registro temporaneo di laboratorio e usa copie dei record archiviati. La ricevuta del testimone Qt dimostra il collegamento tra chiusura e disposizione nella replica. La procedura sul registro di produzione resta soggetta alla revisione e all’autorizzazione per la prenotazione v12. La finestra PixInsight reale era ancora presente e il record canonico aveva lo stesso SHA-256 prima e dopo.

Per riprodurre usare PowerShell 7 nella sessione interattiva di DSG‑Shared. Il collaudo richiede il Python verificato, il testimone Qt, la primitiva di chiusura e la replica di disposizione con le impronte già fissate. I file della prova sono conservati su H:.
