# BKL-046 · Consegna, ricevuta e chiusura sotto la stessa prenotazione

Il collaudo su DSG-Shared usa R4 installato con registro isolato, un padre fissato da R4, una finestra Windows non attivante e un helper Node. L'helper consuma la consegna e scrive e rilegge le sentinelle con il modulo di trasporto. Il supervisore osserva l'uscita a zero dallo stesso handle, verifica i file e cattura e chiude la finestra associata. R4 rilascia solo dopo l'uscita del padre. Un'attestazione di consumo alterata blocca la cattura, la chiusura e il rilascio. I rapporti di due esecuzioni coincidono.

Il test genera la ricevuta terminale nel banco di prova. L'helper usa la generazione ricevuta nel proprio scambio di prova. La catena di produzione deve trasmettere la ricevuta dal PJSR originale e conservare l'autorità R4 anche durante lo scambio dell'endpoint. Servono revisione del pacchetto esatto e ammissione prima di eseguire PixInsight.
