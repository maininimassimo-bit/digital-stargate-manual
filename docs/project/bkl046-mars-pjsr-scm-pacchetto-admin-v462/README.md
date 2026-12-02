# BKL-046 — Pacchetto amministrativo della sonda MARS

Il manifest vincola 13 file per la directory separata DSG-MARS-PJSR-Transition in Program Files. Include l'avvio osservato v461, i componenti di verifica e il file transition.lock iniziale. L'installatore verifica i file prima di copiarli, crea una directory di staging con DACL protetta, verifica i file e pubblica con una rinomina senza sovrascrittura. Verifica di nuovo i contenuti e le ACL sulla destinazione. La modalità Install richiede Windows PowerShell 5.1 con token amministrativo. Il servizio non rientra nelle operazioni dell'installatore.

In Windows PowerShell 5.1 su DSG-Shared, il collaudo ha creato e verificato i 13 file in una replica NTFS. Ha respinto il token ordinario sul percorso di produzione, la destinazione già presente e il contenuto alterato del lock. Una seconda creazione della directory ha restituito Win32 183. La replica è identica. La prova positiva usava il SID del proprietario ordinario nella replica. La proprietà Administrators e la DACL della directory reale richiedono verifica durante l'installazione amministrativa.

Il pacchetto riguarda la preparazione della sonda. La registrazione SCM, l'avvio osservato e l'ammissione PixInsight sono passaggi distinti. La prenotazione R4 canonica rimane trattenuta.

