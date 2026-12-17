# BKL-046 DECam V4. Identità temporale del padre nella prova grafica

Il lettore del broker trasferisce al verificatore grafico il FILETIME conservato dall’osservatore R4. Prima di restituirlo lo confronta con il riscontro FD3 e con il PID del padre già legato alla prenotazione. Il lettore precedente verificava questi dati ma restituiva soltanto il PID. Il verificatore della prova grafica respingeva pertanto la proiezione precedente prima di emettere la sfida.

Su DSG-Shared, tre processi effettivi e il codice del coordinatore installato hanno fornito il riscontro da un registro di replica. Il test Node ha verificato una prova firmata con una chiave Ed25519 effimera usando il verificatore grafico destinato alla produzione. Ha respinto il FILETIME mancante e la deriva dopo la firma. Restano coperti i rifiuti per record alterato, richiesta difforme e padre terminato.

La firma grafica di prova usa un testimone simulato. Il registro canonico, il servizio protetto e PixInsight restano fuori dall’esecuzione di questo test. La revisione e l’ammissione R4 richiedono i riscontri di produzione previsti.
