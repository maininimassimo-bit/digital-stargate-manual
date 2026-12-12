# BKL-046 · Processi testimone per la custodia API-probe R4 v734

Il collaudo usa il modulo comune corretto già fissato dai due descrittori storici, con il prefisso di autenticazione e l'adattatore verificati come in v540. Su DSG-Shared, Node 24.22.3 ha creato nove processi testimone per esecuzione. Il canale FD3 è reale. Il PID è quello del processo figlio e il valore del tempo di creazione è fissato dal test. Il custode, il protocollo di completamento del padre e le ricevute R4 sono simulati. Il binding del modulo storico è BKL-051. [Riscontro](riscontro.json)

| Caso | Esito |
| --- | --- |
| Custode esce prima di LEASE_READY | Il padre non parte. |
| PID difforme su FD3 e conferma con tempo difforme | Entrambi bloccano l'associazione prima della lettura dello stato simulato. L'oggetto originale del padre resta tracciato. |
| Custode esce dopo l'associazione | Il test osserva il codice 37 e il controllo del custode rifiuta l'avanzamento. |
| Percorso positivo | L'oggetto ChildProcess e il PID coincidono. Padre e custode escono con codice 0 e l'adattatore legge la ricevuta simulata. |

Due esecuzioni hanno prodotto lo stesso JSON. Conservare verifica.cjs e testimone.cjs nella directory v734 accanto all'archivio v540. Il rapporto riguarda la regressione su pipe e processi reali. Restano da verificare la creazione Windows misurata nel flusso qualificato, il coordinatore operativo e la prova scientifica ammessa. Nessun accesso al registro R4 operativo, nessuna ammissione e nessun avvio PixInsight.