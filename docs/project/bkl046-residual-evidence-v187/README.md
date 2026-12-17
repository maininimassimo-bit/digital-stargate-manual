# BKL-046 · Finestra originale e ricevuta della prova dei 12 byte

Il supervisore ha aperto una finestra testimone Windows senza attivarla, nella sessione corrente. R4 ha associato il processo originale in stato isolato. L'identità della finestra è stata verificata con l'handle originale, il PID, il FILETIME, la sessione e l'assenza di altre finestre candidate. Il primo piano è rimasto invariato nel rilevamento effettuato alla consegna.

Nel caso valido il supervisore ha verificato due volte il digest della ricevuta e le sentinelle. Ha acquisito soltanto la finestra legata al processo, verificato i colori attesi, inviato una sola richiesta ordinaria di chiusura e osservato l'uscita a zero. R4 ha quindi rilasciato la prenotazione di prova. Una ricevuta riferita a un PID diverso o sentinelle alterate hanno impedito sia la cattura sia la chiusura. Le due prenotazioni sono rimaste trattenute.

La finestra e la ricevuta sono testimoni sintetici. Per la prova nativa il produttore della ricevuta e il supervisore devono usare lo stesso descrittore e la stessa prenotazione. Il fascicolo eseguibile richiede revisione e ammissione. PixInsight è rimasto chiuso.
