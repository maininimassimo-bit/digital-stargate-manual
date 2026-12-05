# BKL-046 — chiusura grafica dal terminale DECam

La chiusura candidata vincola permesso monouso, prenotazione R4, richiesta scientifica, nonce, descrittore, ricevuta terminale, screenshot e identità del processo e della finestra. Ricontrolla ricevuta, custodia, processo e scadenza dopo il consumo del permesso e prima del comando grafico. La prova d’uscita confronta il codice e l’identità sull’handle originale con l’esito riferito dal processo padre.

Il test usa una vera finestra Qt nella sessione interattiva di DSG-Shared, il codice R4 installato in tre registri temporanei e il comando ordinario WM_CLOSE. Il caso valido ha catturato la finestra, osservato l’uscita con codice 0 e ottenuto una ricevuta di rilascio dalla replica. Una ricevuta alterata e un permesso scaduto hanno lasciato vive le rispettive finestre al momento del rifiuto. Le prenotazioni delle due repliche sono rimaste trattenute. Sono stati respinti i tentativi ripetuti.

La ricevuta scientifica e il servizio di autorizzazione del collaudo sono simulati. Il test non avvia PixInsight e non tocca la prenotazione del registro canonico.
