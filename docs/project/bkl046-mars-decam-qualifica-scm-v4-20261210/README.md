# BKL-046 MARS DECam · qualifica del canale con SCM e sessione 0

Su DSG-Shared, un servizio temporaneo ha scambiato una sfida con un osservatore in sessione 2 attraverso la named pipe Win32. Windows ha confermato il PID dei due endpoint. Il servizio era in sessione 0 con il SID virtuale previsto e un token ristretto. La risposta è stata verificata dal servizio prima della conferma.

Il primo tentativo con entrambi i processi attivi ha rilevato che il SID dell'osservatore non poteva aprire il processo del servizio. Nel collaudo riuscito ciascun processo temporaneo ha concesso soltanto interrogazione limitata e attesa sull'oggetto del proprio processo al SID del peer. Il servizio temporaneo è stato rimosso e la rilettura di SCM ha confermato che non ne restavano istanze.

La prova qualifica il canale e il token reale di un servizio temporaneo. Lo scambio era una sfida diagnostica. Restano da qualificare la firma V4 e la custodia DPAPI nel servizio operativo, le revisioni reali e l'ammissione R4. Nessuna modifica al coordinatore canonico e nessun avvio di PixInsight.
