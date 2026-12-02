# BKL-046 · Pipe locale per il testimone v350

Il listener crea una sola istanza con rifiuto dei client remoti impostato nel kernel. Usa I/O overlapped, limiti di attesa e frame di massimo 4.096 byte. Su DSG-Shared, la seconda istanza è stata respinta e l'attesa senza client è scaduta.

I testimoni Qt diretto e tramite helper hanno trasmesso il frame. Sei scenari con processi Windows reali hanno verificato le due fasi del processo originale, il rifiuto di un altro PID, un nonce alterato, l'ammissione persa, il silenzio e il frame oltre il limite. Le repliche sono identiche. Il rifiuto dei client remoti è configurato e non è stato provato tramite una connessione remota.

Resta da provare il collegamento dalla classe File di PJSR nella build di PixInsight installata dopo revisione e ammissione R4. Nessuna prova nativa o chiusura scientifica.

Fonte [CreateNamedPipeW](https://learn.microsoft.com/en-us/windows/win32/api/namedpipeapi/nf-namedpipeapi-createnamedpipew) e [CancelIoEx](https://learn.microsoft.com/en-us/windows/win32/api/ioapiset/nf-ioapiset-cancelioex).
