# BKL-046 MARS DECam · bootstrap del padre originale V4

Il bootstrap verifica il runtime Python, il soggetto V4 e il manifest del launcher. Rilegge i 63 membri dell'archivio e i 20 riferimenti installati, prepara in una directory temporanea i 43 file necessari al padre e ne importa i moduli. Per l'esecuzione richiede i tre handle di pipe originali e consegna le richieste all'ingresso FD3 con custodia dell'esito incerto.

Su DSG-Shared, il controllo separato ha respinto l'avvio diretto privo di FD3, un soggetto difforme, un manifest difforme e un profilo diverso da 221. Il bootstrap stesso, eseguito con l'adattatore FD3 installato e R4 in replica, ha trasmesso PID e FILETIME. Ha poi respinto un messaggio di continuità con soggetto diverso e la prenotazione di replica è rimasta trattenuta senza richieste di rilascio.

La directory di lavoro V4 su O: è stata predisposta. Il controllo ha verificato lettura e scrittura e oltre 1,20 miliardi di byte disponibili a fronte dei 540.311.552 richiesti. Il file di prova è stato rimosso.

I soggetti usati nei due collaudi erano di prova. Restano da collegare l'operatore ai mandati verificati attraverso il servizio e da completare le revisioni reali e l'ammissione R4. Nessuna ammissione canonica e nessun avvio di PixInsight.
