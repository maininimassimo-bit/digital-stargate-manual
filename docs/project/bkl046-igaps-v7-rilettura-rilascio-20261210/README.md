# BKL-046 | Candidata IGAPS v7 per la rilettura del rilascio

Nella v6 la perdita della conferma del canale interrompeva
il percorso prima della rilettura dei record R4. La prova
isolata riproduce il difetto con una sola richiesta di
rilascio e zero consultazioni della ricevuta.

La v7 effettua una sola richiesta, dopo aver verificato
l'uscita normale e l'identità del processo originale. Poi
consulta i record R4 anche se la risposta del canale manca.
Una ricevuta canonica valida consente di riferire il rilascio
specificando se anche la conferma del canale è stata verificata.
Se la ricevuta manca o è difforme, l'esito resta non verificato.

Il controllo del launcher usa sette scenari isolati. Il
lettore canonico, collaudato separatamente, respinge un
rilascio assente, una prenotazione ancora attiva, un'identità
originale alterata e un'uscita non normale. Le due build
della candidata sono identiche e il loader verifica i 57
file vincolati contro l'installazione R4 della VM.

La candidata modifica solo `release_guard.cjs` e
`launcher.cjs`. Le revisioni indipendenti e le firme
devono riferirsi al nuovo soggetto. Il collaudo ha usato
record in memoria e non ha richiesto ammissione.
