# BKL-046 · Integrazione candidata con l'adattatore R4 v597

Il collaudo carica in sola lettura i byte dell'adattatore R4 installato, verifica l'impronta indicata nel manifesto canonico e simula i processi e il registro in memoria. Nell'esito positivo la richiesta è autenticata prima dell'avvio del custode. Il padre originale viene creato dopo `LEASE_READY` e riceve il messaggio di proseguimento soltanto dopo `ORIGINAL_BOUND` e la rilettura dei record associati. Il comando di rilascio segue l'uscita senza errori del padre e la conferma di custodia dei 24 casi.

Le sei prove negative coprono richiesta respinta, ammissione rifiutata, identità del padre difforme, registro con operazione diversa, uscita non riuscita e custodia incompleta. Nessuna invia il comando di rilascio. Il controllo conserva l'identità di processo come PID e FILETIME decimale senza convertirlo in un numero JavaScript. Due esecuzioni hanno prodotto lo stesso rapporto.

Il modulo resta candidato. Il collaudo usa sostituti per l'autenticazione, i processi, la rilettura e la custodia. Restano da collegare il padre che esegue la cattura PJSR, la verifica Win32 e il deposito permanente. Il pacchetto completo richiede revisione indipendente prima di una richiesta reale. Il collaudo non ha avviato processi né scritto nel registro R4.
