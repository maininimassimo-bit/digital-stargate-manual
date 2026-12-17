# BKL-046 · Bootstrap PixInsight per il confronto IGAPS

Il supervisore deve produrre un ticket firmato Ed25519 dopo avere ottenuto il binding. L'entry riceve la policy da una sorgente autenticata del launcher. Verifica l'impronta indipendente della chiave pubblica, la firma, la scadenza e il legame a soggetto, richiesta, prenotazione, processo e directory. Consuma il ticket creando una ricevuta esclusiva prima di chiamare l'endpoint. Il controllo dell'istante di creazione e della discendenza resta nel verificatore degli handle che l'endpoint consulta.

Il bootstrap PJSR avvia il bridge dedicato tramite ExternalProcess e passa la connessione all'adattatore numerico. Chiude l'ingresso e conserva il processo quando la terminazione ordinaria non è verificata. L'entry deve fissare i percorsi e le impronte dell'eseguibile, del bridge e del descrittore prima dell'avvio.

Il collaudo usa chiavi effimere, firme reali e un endpoint simulato. Verifica un solo inoltro, rifiuta la replica del ticket e copre quindici controlli negativi o di ciclo di vita, fra cui firma estranea, scadenza, processo e prenotazione diversi, modifica dopo la firma e uscita anomala del bridge. Il collaudo usa solo i metodi ExternalProcess documentati dall'installazione. La prova con l'ABI reale e la custodia autenticata del launcher restano da revisionare. Nessun avvio PixInsight.
