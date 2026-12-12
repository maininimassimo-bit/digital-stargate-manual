# BKL-046 — flusso DECam con R4 in replica

Il collaudo esegue il codice R4 installato, con SHA-256 verificato, in tre registri temporanei separati. R4 lega il padre Python originale tramite PID, FILETIME e processo operatore. Il padre osserva i tre processi e rilegge gli originali della prenotazione prima e durante l’uso del supervisore DECam.

Nel caso valido il supervisore ha completato il flusso simulato Orion–M20. Il testimone Qt è uscito con codice 0 e l’operatore ha ottenuto una ricevuta di rilascio dal coordinatore della replica. Le due repliche con un profilo alterato hanno bloccato la richiesta Orion e mantenuto la prenotazione senza ricevuta di rilascio.

PixInsight non è stato avviato. I prodotti scientifici e il permesso di avvio sono fixture. Il risultato M20 è rimasto NEGATIVE_CAUSE_UNPROVEN. La chiusura del testimone tramite stdin non qualifica il comando grafico per PixInsight. Il registro canonico R4 è stato riletto e la sua prenotazione trattenuta è rimasta identica.
