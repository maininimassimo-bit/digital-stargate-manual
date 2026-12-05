# NGC288 · Ingressi candidati per il confronto PixInsight

L'archivio conserva tutte le 64 combinazioni stella–posa del confronto precedente, comprese le 23 con supporto insufficiente usando la maschera FLT. Per ciascun caso contiene FITS separati per segnale, errore, correzione di area e tre piani DQ interi. I DQ usano il FLT originale, la sostituzione del solo bit 4096 con il replay AstroDrizzle e l'azzeramento del solo bit 4096. Il manifesto include i risultati offline di tutte le varianti, le coordinate di origine a zero e il protocollo di fotometria congelato. [Confronto di origine](../bkl046-ngc288-rigioco-maschere-fotometria-20261204/README.md)

Due esecuzioni su copie verificate degli ingressi hanno prodotto archivi identici. La rilettura ha controllato le matrici dei FITS e le impronte di tutti i 385 membri. Lo ZIP è custodito su H con SHA-256 39e9e90ce5569d5a791d2f6d6eb81d309d9d5e019296b3eaf75c406ef29090a7.

Prima di misurare il comportamento scientifico con PixInsight, il testimone deve verificare orientamento, valore dei campioni e decodifica dei DQ interi nel lettore nativo. Il confronto deve conservare i 64 casi e gli esiti di supporto, flusso e fondo per le tre varianti. L'esecuzione richiede ammissione R4. Nessuna prova PixInsight è stata eseguita per questo pacchetto.
