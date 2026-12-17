# BKL-046 · Servizio Python per lo scambio con PJSR

Il servizio rilegge la richiesta prima di pubblicare una risposta esclusiva. Controlla sequenza, nonce, descrittore, generazione e identità. Per la consegna chiama il supervisore che osserva gli handle Windows. Una risposta contiene il digest dei byte della richiesta. Un errore rende inutilizzabile lo scambio per quella prenotazione.

Su DSG-Shared due serie con il codice R4 installato e un registro isolato hanno coperto il caso valido e tre rifiuti. Una richiesta con nonce estraneo non ha ottenuto risposta o consegna. L'alterazione del record R4 ha impedito la scrittura e l'alterazione dell'attestazione ha impedito la chiusura. Il caso valido ha scritto i 12 byte, chiuso la finestra testimone e rilasciato dopo l'uscita del padre.

Nel banco di prova il testimone avvia l'helper prima del boot dello scambio e la ricevuta terminale è sintetica. Il launcher deve verificare l'autorità prima che esista l'helper, mantenere gli handle dopo la consegna e collegare lo scambio al processo PJSR nativo. Seguono revisione indipendente e ammissione. Nessun avvio PixInsight.
