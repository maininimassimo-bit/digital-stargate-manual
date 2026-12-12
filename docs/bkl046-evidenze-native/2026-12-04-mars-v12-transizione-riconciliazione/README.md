# BKL-046 MARS v12. Riconciliazione sotto blocco in replica

Due esecuzioni su DSG-Shared hanno dato lo stesso esito. Ciascuna ha verificato una transizione ordinaria in laboratorio, tre arresti del processo in punti distinti della pubblicazione e sette rifiuti. Il riavvio del processo riutilizza la ricevuta esatta e conserva identità e contenuto degli originali. I file testimone restano aperti in sola lettura per tutta la transizione. La ricevuta amministrativa viene pubblicata prima di archiviare il record attivo. Il laboratorio non produce un released.json.

Il nucleo usa handle Windows e il blocco esclusivo della replica. Per la directory di stato usa un handle per gli attributi, il controllo dell'identità del percorso prima delle operazioni e le rinomine senza sostituzione. Questa scelta consente la pubblicazione sulla replica NTFS. La protezione del percorso di stato resta un prerequisito da verificare prima di qualsiasi uso reale. Le interruzioni simulate riguardano il processo, senza prova di spegnimento o perdita di alimentazione.

L'emittente e l'inventario dei processi sono simulati. La verifica in produzione dovrà integrare la fiducia effettiva, la prova di uscita dello stesso processo e i controlli reali sugli antenati. La prova non installa un esecutore, non tocca il registro canonico e non qualifica MARS scientificamente.
