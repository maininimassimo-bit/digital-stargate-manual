# BKL-046 — Risposta di rilascio persa v602

Il collaudo ripete le quattro prove v601 e aggiunge la perdita della sola risposta LEASE_RELEASED. Il coordinatore R4 reale scrive la ricevuta e rimuove active.json nel registro isolato. Il banco scarta la risposta dopo la scrittura, conta le richieste inviate e verifica direttamente la ricevuta.

Con risposta assente il launcher ha segnalato un errore, senza dichiarare il rilascio e senza inviare una seconda richiesta. Il registro di prova conteneva una ricevuta con dati concordi con l'acquisizione e con codice di uscita del padre pari a zero. Il collaudo registra la sua impronta. Nei tre casi precedenti di errore, nessun RELEASE è stato inviato e le prenotazioni sono rimaste trattenute.

Il banco legge il registro dopo la chiusura del custode. Per l'uso nativo va ancora collegato il riscontro del registro canonico al dossier della singola prova. Il conteggio dei reperti era simulato. PixInsight è rimasto chiuso.
