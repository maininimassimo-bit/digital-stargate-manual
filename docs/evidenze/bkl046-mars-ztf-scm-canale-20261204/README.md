# BKL-046 MARS · Carico candidato per il canale di firma Orion/M20

Il carico espone due richieste in ordine, avvio e chiusura. Verifica il client associato, il tentativo e l'ammissione prima e dopo la firma. La fase avanza dopo la conferma di ricezione. Un errore interrompe il carico per l'iscrizione corrente.

Su DSG-Shared, due repliche hanno collegato processi distinti con pipe Win32 e controlli kernel sull'identità originale del client. Il caso valido ha fatto verificare due permessi firmati con DPAPI CurrentUser. Hanno prodotto zero permessi accettati i casi con client estraneo, fase errata, iscrizione estranea, ammissione persa dopo la firma e conferma mancante.

È stata corretta una condizione di concorrenza quando il client apre la pipe prima della richiesta di connessione del server. In quel caso CPython segnala l'evento senza un'operazione pendente. Il carico accetta la connessione solo dopo la verifica del processo tramite kernel. Il caso anticipato ha completato entrambe le fasi. [ConnectNamedPipe](https://learn.microsoft.com/en-us/windows/win32/api/namedpipeapi/nf-namedpipeapi-connectnamedpipe) · [Implementazione _winapi](https://github.com/python/cpython/blob/3.12/Modules/_winapi.c)

Le osservazioni scientifiche e lo stato di ammissione sono fixture. Il token interattivo è quello della prova. Restano da vincolare le letture operative al servizio SCM e da collaudare quel token. Nessuna modifica al servizio installato, richiesta R4 canonica o esecuzione PixInsight.