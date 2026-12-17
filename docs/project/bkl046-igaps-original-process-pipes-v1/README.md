# BKL-046 · Pipe del processo originale per il deposito IGAPS

L'endpoint Node riceve il contesto da un canale distinto dallo stream numerico. Prima di aprire lo storage verifica che il proprio padre imposto da Windows abbia il PID del processo numerico atteso. Il verificatore Python mantiene anche l'handle di quel processo. Controlla parentela e istante di creazione prima e dopo la rilettura R4, così la sola corrispondenza del PID non basta per ottenere una scrittura.

Due repliche con il codice R4 installato e un registro di prova usano quattro ruoli Windows reali: operatore, custode, padre originale e suo processo figlio testimone. L'endpoint è figlio del testimone. Ogni replica invia diciannove richieste su pipe reali e deposita sedici immagini. I due casi negativi usano un PID estraneo o l'istante di creazione errato e lasciano lo storage vuoto.

Il passaggio del contesto via descrittore privato è l'interfaccia del collaudo. Per il launcher nativo il contesto deve provenire dallo stesso supervisore autenticato che ottiene e verifica la prenotazione. Restano da integrare il bootstrap PixInsight, il percorso di uscita e la verifica post-uscita sullo stesso soggetto. Nessun avvio PixInsight e nessuna scrittura sul registro canonico nel collaudo.
