# BKL-046 · Risposta su NTFS e attestazione della pipe

Il padre confronta la SHA-256 dei byte riletti dalla mailbox con il frame ricevuto dalla pipe. Il PID associato dal kernel deve coincidere con il processo originale, verificato sul suo handle. Il digest viene verificato prima della lettura degli artefatti.

Il collaudo ha riprodotto un difetto nell’ordine di connessione. Con il client già collegato, il wrapper Python non restituiva il completamento atteso per la richiesta avviata in ritardo. La candidata ora avvia la richiesta di connessione in overlapped I/O prima di creare il figlio. Il padre attende il completamento quando legge la prima risposta. In assenza del client, sono stati verificati il timeout e la chiusura con la richiesta pendente. [Documentazione Win32 di ConnectNamedPipe](https://learn.microsoft.com/en-us/windows/win32/api/namedpipeapi/nf-namedpipeapi-connectnamedpipe)

Due repliche su DSG-Shared hanno accettato Orion e M20 validi. Una risposta Orion alterata o un PID diverso hanno impedito qualsiasi lettura degli artefatti. Una risposta M20 alterata ha conservato solo l’accettazione Orion. Il client era Qt, gli artefatti erano sintetici e il registro canonico R4 è rimasto invariato. Restano la revisione e il collaudo con PJSR nella build installata.
