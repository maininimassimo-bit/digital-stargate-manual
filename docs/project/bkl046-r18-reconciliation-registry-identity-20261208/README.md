# BKL-046 · Identità del registro nel riscontro R4

Il riesame ARB di R8 ha verificato la correzione EPIPE e il rilascio post-exit in replica. Il pacchetto completo resta bloccato. Il lettore R8 poteva classificare come verificato un registro differente oppure un record del padre sostituito. ARB ha inoltre rilevato che il lettore è fissato dal soggetto, ma il compositore non lo include come ingresso operativo autenticato.

La nuova candidata confronta tutti gli identificativi della catena di directory dello stato e l’identità del lock aperto con esclusione, con i valori attesi da una fonte indipendente. La ricevuta del custode conserva identità e impronte dei record acquired e original già tenuti dal rilascio. Il lettore conserva il suo accesso in sola lettura e confronta i riferimenti con gli oggetti effettivamente aperti. Il rapporto conferma anche il caso con una prenotazione successiva e quello con ricevuta scritta prima di una disposizione rifiutata.

Undici casi in replica NTFS includono tre nuovi rifiuti. Una copia del registro, un lock sostituito e un record original sostituito a parità di byte restano tutti incerti. I file osservati sono stati verificati per impronta prima e dopo.

Questa candidata richiede un ingresso operativo verificato che importi il custode esatto, riceva i pin da una configurazione indipendente revisionata e fissi il percorso canonico. I pin di replica sono raccolti dal banco prima dei casi di sostituzione. Nessuna installazione o lettura del registro canonico, nessuna ammissione e nessun avvio PixInsight.

Riproduzione su DSG-Shared con Python isolato, collauda.py e un nuovo nome per il rapporto JSON.