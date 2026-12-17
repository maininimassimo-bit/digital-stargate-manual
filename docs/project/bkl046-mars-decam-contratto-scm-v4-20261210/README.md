# BKL-046 DECam V4. Verifica della richiesta SCM

Il controllo rilegge l’impronta della richiesta, il manifest e ogni file del runtime estratto. Verifica le firme ARB, RQ, iscrizione e operatore, poi la firma del ruolo deployment sulla richiesta destinata al servizio. La richiesta firmata fissa il pacchetto, il manifest dell’osservatore, il commento di attestazione, la finestra temporale, l’iscrizione, la prenotazione R4 e l’impronta della ricevuta di acquisizione.

Il controllo finale confronta la prenotazione prima e dopo la regola di verifica. La configurazione restituita al broker contiene l’impronta dell’osservatore ricalcolata sui file effettivi. L’ingresso reale fissa il trust delle cinque chiavi pubbliche commissionate. La replica usa firme effimere e un riscontro simulato.

I collaudi hanno respinto trust di prova sull’ingresso reale, attestazione pendente, firma del ruolo sbagliato, scadenza, commento diverso, runtime alterato e deriva R4. Restano da collegare il dispatcher Windows e il lettore della richiesta protetta, poi da qualificare l’insieme in sessione 0. Nessuna modifica al servizio, al registro canonico o a PixInsight.
