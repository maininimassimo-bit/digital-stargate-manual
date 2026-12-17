# BKL-046 — startup DECam custodito prima della firma

Il padre R4 prepara lo startup, il frammento XSPD e la ricevuta di preparazione, li rilegge sotto custodia Win32 e poi chiede il permesso di avvio. Il lettore Node verifica i byte della libreria congelata e del binding ricavato dallo startup, il frammento XSPD, le identità NTFS e la prenotazione osservata. L’avvio resta successivo alla verifica e al consumo del permesso e all’ultima rilettura sotto custodia.

Il replay completo su DSG-Shared ha letto in Node lo startup prima dell’emissione simulata. Una scrittura concorrente sul file custodito è stata respinta da Windows e un binding atteso difforme ha interrotto la rilettura. Il caso valido ha eseguito Orion e M20 sul testimone Qt, lo ha chiuso ordinariamente e ha verificato il rilascio R4 in replica. Gli errori di profilo e scadenza hanno trattenuto le rispettive prenotazioni di replica.

I prodotti scientifici, il processo PixInsight e i permessi di produzione sono simulati. Il codice non installa il firmatario o il servizio Windows. Il registro canonico è rimasto invariato.
