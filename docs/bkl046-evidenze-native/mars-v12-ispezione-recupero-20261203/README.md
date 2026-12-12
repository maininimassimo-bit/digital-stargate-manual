# BKL-046 · Ispezione per il recupero MARS v12

L'ispezione apre in esclusiva il lock canonico e rilegge i tre record già archiviati. Nella verifica riuscita, i PID originari del custode, del padre e del chiamante erano assenti. L'unico PixInsight presente era il PID 12004 nella sessione 2. Processo, FILETIME, finestra, eseguibile, padre e argomento PJSR coincidevano con la prova ammessa. Nessun record di uscita o di disposizione amministrativa risultava presente.

Il primo tentativo dell'ispezione ha rilevato un PID antenato in uso e si è fermato. Una seconda lettura ha verificato l'assenza di tutti e tre i PID. La condizione va verificata di nuovo prima di ogni azione. L'errore del primo tentativo resta un motivo di arresto del verificatore.

La chiusura ordinaria supervisionata del tentativo originario non è proseguibile senza il custode e l'handle del padre. Il recupero richiede revisione della procedura straordinaria, nuova verifica della finestra, un solo comando ordinario di chiusura, osservazione dell'uscita e riconciliazione specifica sotto lock. La ricevuta amministrativa deve preservare i record originali. L'esecutore della precedente v334 è vincolato a un'altra prenotazione.

L'ispezione non ha inviato input alla finestra, scritto nel registro o richiesto una nuova ammissione.
