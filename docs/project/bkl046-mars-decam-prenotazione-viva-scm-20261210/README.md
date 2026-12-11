# BKL-046 MARS DECam · lettura di una prenotazione viva da sessione 0

Su DSG-Shared un servizio temporaneo con SID ristretto ha riletto una prenotazione R4 viva in replica mantenendo gli handle originali di chiamante, custode e padre. Ha verificato la relazione tra i processi, gli orari di creazione e le impronte del record attivo e dei record di acquisizione e del padre. Due riletture durante l'esecuzione sono risultate identiche.

Il custode ha respinto il primo testimone perché era nato prima della pubblicazione dello stato pronto. Nel collaudo riuscito il padre è stato creato dopo quel riscontro. Il servizio ha poi rifiutato un FILETIME del chiamante alterato e ha respinto la prenotazione come prova di liveness dopo l'uscita del padre.

I tre processi di prova hanno concesso al SID del servizio soltanto interrogazione limitata e attesa sui propri handle. Al termine è stato chiuso il canale del custode senza inviare rilascio, per conservare i record della replica. Una rilettura ha confermato che i record corrispondevano alle impronte e che la ricevuta di rilascio era assente. Il servizio temporaneo è stato rimosso. I quattro file R4 canonici sono rimasti invariati, senza prenotazione attiva e senza avvio di PixInsight.
