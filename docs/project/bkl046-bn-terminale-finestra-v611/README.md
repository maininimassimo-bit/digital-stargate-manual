# BKL-046 — Associazione del terminale alla finestra v611

Il lettore riusa tre componenti Windows e Sky verificati per SHA-256. Controlla PID, FILETIME, handle e sessione prima e dopo la lettura. Confronta il messaggio atteso con la console e con l'accessibilità della stessa finestra. Il manifesto lega alla prenotazione le impronte del frame, del testo e dei metadati di osservazione.

Il collaudo ha usato il terminale generato dalla fixture v610 e un provider grafico simulato. Ha respinto cinque difetti, fra cui il terminale duplicato in un'intera sorgente di accessibilità, il cambio di PID fra le letture e la revisione di un frame diverso. La prova non qualifica una sessione grafica o una console PixInsight effettiva. Per il percorso nativo la revisione deve provenire dal provider interattivo autorizzato e il launcher deve conservare l'handle originale fino all'uscita.
