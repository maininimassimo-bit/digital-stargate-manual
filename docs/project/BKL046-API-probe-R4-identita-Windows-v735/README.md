# BKL-046 — Collaudo offline dell'identità Windows nel coordinatore R4

Il test su DSG-Shared ha eseguito il codice installato del coordinatore, verificato con SHA-256 prima di ogni avvio. Il processo orchestratore ha creato separatamente il custode R4 e il processo testimone. R4 ha usato il proprio inventario ToolHelp e WTS e ha verificato l'identità Windows effettiva del testimone tramite PID, processo creatore e FILETIME. Il registro del collaudo era su C: in una cartella temporanea distinta dal registro operativo.

Due serie complete hanno prodotto lo stesso esito. Dopo l'uscita ordinaria del testimone con codice zero, R4 ha emesso la ricevuta e rimosso la prenotazione di prova. Nei casi FILETIME alterato e rilascio chiesto a processo vivo, R4 ha respinto la richiesta e conservato la prenotazione di prova. Il caso FILETIME alterato non ha creato il record di identità originale.

Un tentativo precedente ha completato la prima serie e i primi due casi della seconda. Nell'ultimo caso il sottoprocesso d'inventario è uscito con codice 1 prima di LEASE_READY e il registro di prova non ha acquisito una prenotazione. Il motivo interno del sottoprocesso non è esposto dal traceback raccolto. Il riscontro separato di 24 coppie ToolHelp/WTS non ha riprodotto il problema.

Il test riguarda il custode e l'identità di processo su Windows. Il testimone e l'orchestratore erano Python. La verifica del trasporto Node/FD3 appartiene all'evidenza precedente. L'ammissione reale, il launcher completo e il risultato scientifico restano da verificare. PixInsight è rimasto chiuso.