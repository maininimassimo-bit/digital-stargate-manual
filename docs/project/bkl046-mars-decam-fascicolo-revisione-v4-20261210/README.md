# BKL-046 MARS DECam v4 — evidenze per la revisione

Il manifest lega 13 file locali ai byte riletti da cinque commit GitHub.
Comprende l'archivio del bootstrap FD3, il modulo della sessione v4, il
trust pubblico candidato, i riscontri del firmatario in Sessione 0 e le
tre ricevute R4 del ciclo di chiusura e rilascio in replica.

Il verificatore controlla l'identita' dei byte, l'impronta del pacchetto
base, il rifiuto di un soggetto FD3 difforme e di un replay nella sessione,
e la corrispondenza tra prenotazione, uscita verificata e ricevute.
Le prove usano materiale scientifico simulato.

Per ripetere la verifica su DSG-Shared, passare al verificatore Python
il percorso del client GitHub CLI in --gh e manifest.json in --output.
Se il manifest esiste gia', il programma controlla che il risultato sia
identico byte per byte.

Restano da collegare il launcher al firmatario operativo, acquisire
l'attestazione del trust, completare ARB e RQ, autorizzare il deployment
e ottenere l'ammissione R4 canonica prima di avviare PixInsight.
