# BKL-046 MARS DECam — avvio SCM R5 a tentativo unico

Il candidato rilegge l'attestazione GitHub, le impronte del job e del passaggio di consegne, i permessi del deposito e la prenotazione R4 viva. Registra l'intento immutabile prima di cambiare il solo ImagePath del servizio. Rilegge la configurazione e annota l'ingresso in StartService prima della chiamata. La ricevuta arriva solo dopo avere osservato SERVICE_RUNNING, un PID valido e lo stesso ImagePath. [StartServiceW](https://learn.microsoft.com/en-us/windows/win32/api/winsvc/nf-winsvc-startservicew)

Un errore prima dell'ingresso in StartService permette di ripristinare il comando di commissionamento soltanto dopo aver confermato il servizio fermo e la configurazione esatta. Un errore dopo l'ingresso conserva intento e riscontro e richiede ispezione. La presenza del giornale impedisce di ripetere l'avvio. Il componente non termina processi né libera prenotazioni.

Il collaudo ha usato chiamate di modifica e avvio simulate. Ha verificato il rifiuto di un secondo tentativo, il ripristino prima dell'avvio e la conservazione dopo un esito incerto, un timeout o una prenotazione cambiata. Il servizio effettivo è stato riletto e trovato fermo con la configurazione di commissionamento invariata. Restano da verificare la transizione reale in Sessione 0 e l'attestazione di produzione.
