# BKL-046 · Client PJSR e endpoint Drizzle su pipe Windows

Il collaudo esegue il codice del client PJSR v185 con un adattatore ExternalProcess simulato. L'adattatore usa un thread Node per comunicare con un helper Windows reale. L'endpoint rilegge il contesto, ne registra il consumo e verifica l'autorità presso il coordinatore R4 installato. Lo stato e gli output del collaudo sono isolati su O. La variante dell'endpoint conserva il protocollo v184 e cambia solo i nomi dei due scenari ammessi nella directory di prova.

Nel caso valido il client ha aperto il canale, scritto e riletto le sentinelle da 12 byte. Il digest della ricevuta lega gli stessi byte all'helper e alla prenotazione. R4 ha rilasciato la prenotazione dopo l'uscita a zero. Nel caso con digest errato l'endpoint non ha consumato il contesto e non ha scritto output. R4 ha trattenuto la prenotazione.

Il collaudo esercita insieme il codice del client, la pipe, l'helper e l'autorità. L'API ExternalProcess e il processo scientifico sono simulati. Per provare la build installata restano il fascicolo eseguibile con il supervisore effettivo, la revisione e l'ammissione. Nessun avvio PixInsight e nessun accesso al registro canonico.
