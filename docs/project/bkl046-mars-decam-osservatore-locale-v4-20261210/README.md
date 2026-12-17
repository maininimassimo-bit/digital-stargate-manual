# BKL-046 MARS DECam — prova della finestra dal lato interattivo

Il lato interattivo costruisce i dati attesi della finestra dalla prenotazione osservata e dalla propria lettura locale. Il processo Python del canale richiede quei dati all'osservatore prima e dopo la risposta firmata. Il processo del servizio può inviare la sfida, ma i suoi campi devono corrispondere ai dati osservati. Il verificatore Win32 controlla la finestra prima della firma.

Il collaudo ha usato una finestra testimone, processi distinti e la pipe effettiva. Ha confermato tre richieste valide. Una modifica dell'impronta della schermata tra le due letture ha bloccato la conferma. Sono stati verificati anche il rifiuto di un processo con istante di creazione errato, il riuso e l'alterazione di una firma.

Il collaudo usa una prenotazione simulata, un ticket di prova e chiavi effimere. La versione installata deve ancora essere collegata alla custodia della chiave e al servizio in Sessione 0.
