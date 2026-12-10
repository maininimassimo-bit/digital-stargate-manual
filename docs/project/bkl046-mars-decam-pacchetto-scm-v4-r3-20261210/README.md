# BKL-046 DECam V4. Pacchetto congiunto del servizio e del padre scientifico

Il runtime R3 contiene 32 file e riferisce 22 dipendenze installate. Include l’archivio e il manifest del padre scientifico aggiornato con l’accesso osservativo al processo figlio. Il preflight rilegge entrambi e richiede le loro impronte nel mandato SCM. Controlla inoltre che il soggetto approvato da ARB e RQ punti al manifest dello stesso padre.

Il collaudo ha ricostruito il pacchetto, caricato il runtime da una directory nuova e verificato la corrispondenza dei due artefatti del padre. Una catena con firme effimere valide, ma associata alla precedente impronta del padre, è stata respinta. Restano coperti i rifiuti per runtime alterato, passaggio di consegne difforme e conferma fuori ordine.

Per la revisione usare le impronte in `manifest-installazione.json`. L’installazione protetta del dispatcher R3 e la prova con SID reale in sessione 0 attendono attestazione e mandato. Il coordinatore R4 resta l’unico gate per una prova nativa. Nessuna modifica al servizio esistente e nessun avvio PixInsight.
