# BKL-046 · Replica di riconciliazione MARS v12

Il collaudo crea registri temporanei da copie dei tre record originali. Verifica impronte e identità NTFS sotto lock esclusivo. Pubblica una ricevuta amministrativa di laboratorio e archivia il record attivo conservandone l'identità. Acquisizione e record del padre restano byte per byte identici. Nessuna ricevuta di rilascio ordinario è creata.

La replica ha superato il percorso normale e il riavvio dopo tre arresti forzati del solo processo testimone. Gli arresti intervengono dopo la scrittura della ricevuta provvisoria, dopo la pubblicazione e dopo lo spostamento del record attivo. Un secondo passaggio conserva l'impronta della stessa ricevuta. La sostituzione del record del padre è respinta sia con byte diversi sia con gli stessi byte su un oggetto NTFS diverso.

Per riprodurre, passare al verificatore l'archivio della prima prova MARS v12 contenente i record originali, rehearse-bkl046-disposition-pinned.py con impronta fissata e un nuovo percorso di rapporto. Il codice accetta solo cartelle temporanee con prova di laboratorio. L'uscita reale di PixInsight, l'autorizzazione e la disposizione sul registro canonico restano fuori dal collaudo.
