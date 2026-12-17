# BKL-046 MARS DECam · sessione integrata V4

L'operatore consuma una sola iscrizione, raccoglie la prenotazione dal padre originale mediante FD3 e mantiene il canale con quel padre. Avvio, chiusura, prova dell'osservatore e riscontro di uscita condividono la stessa prenotazione. Il riscontro indipendente dell'uscita del processo è richiesto prima di emettere il mandato di rilascio. L'adattatore R4 attende poi che anche il padre originale sia uscito con codice zero prima di inviare il rilascio al custode.

Il collaudo usa i byte dell'adattatore FD3 installato e R4 in replica. Il testimone grafico e il produttore scientifico simulato usano lo stesso canale del padre. L'osservatore e il firmatario hanno chiavi di prova distinte, con DPAPI CurrentUser per la chiave del firmatario. Il rapporto include un ciclo valido e un ciclo con prova grafica riusata.

L'operatore integrato espone l'innesto del firmatario e dei riscontri verificati. Restano da qualificare la configurazione reale di SCM e la catena di fiducia e revisione del pacchetto completo. Il collaudo non ha richiesto ammissione canonica né avviato PixInsight.
