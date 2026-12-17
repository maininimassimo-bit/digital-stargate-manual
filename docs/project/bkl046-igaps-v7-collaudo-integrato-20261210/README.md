# BKL-046 | Collaudo integrato della candidata IGAPS v7

Il controllo carica la candidata esatta del rendiconto v500.
Usa il launcher, il registro locale delle iscrizioni,
la scrittura del ticket firmato e il codice di archiviazione
effettivi. I due archivi di prova sono su dispositivi
distinti in H e K. Le firme di esercizio, il processo padre,
l'ammissione, il terminale e la rilettura del registro R4
sono simulati.

| Scenario | Esito |
|---|---|
| Conferma e ricevuta valide | Rilascio registrato dopo la rilettura |
| Conferma persa e ricevuta valida | Rilascio registrato senza conferma del canale |
| Conferma persa e ricevuta durevole assente | Rilascio segnalato come non verificato |
| Rifiuto numerico | Esito archiviato su entrambi i volumi, senza richiesta di rilascio |

Tutti e quattro i tentativi rifiutano il riuso dell'iscrizione.
Nessuno ripete la richiesta di rilascio. Due esecuzioni hanno
prodotto la stessa ricevuta. La candidata conserva la stessa
impronta e attende le revisioni indipendenti per la prova
nativa.
