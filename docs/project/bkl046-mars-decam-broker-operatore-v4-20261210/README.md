# BKL-046 MARS DECam v4 · broker dei mandati dell'operatore

Il broker accetta START_NATIVE e poi CLOSE_NATURAL sulla
named pipe Win32. Verifica che il processo client, l'operazione,
la prenotazione, la sessione e le impronte del registro coincidano
per entrambe le richieste. Conferma la prima fase solo dopo
l'ACK del client. La seconda richiesta deve conservare il binding
di avvio e legare la prova di finestra e il riscontro terminale.

Nel percorso operativo il broker richiede il token del servizio
operatore e mantiene il legame con il PID pubblicato da SCM.
Inoltra al firmatario solo la richiesta verificata. Il punto
di integrazione richiede ancora il firmatario, i riscontri R4
dal registro e l'identità del ponte vincolati dal launcher
approvato. Il broker di per sé non abilita la custodia.

Il banco con processi distinti e named pipe reale ha confermato
entrambi i mandati validi. Firma alterata, PID estraneo e
deriva del registro durante l'emissione hanno dato zero
conferme. Sette prove di formato e correlazione hanno rifiutato
richieste incoerenti. Il token interattivo è stato respinto
all'ingresso operativo, prima di raggiungere il firmatario.

Il test usa chiavi effimere e un server nella sessione
interattiva. Restano da qualificare la composizione del
launcher con la catena operativa e l'esecuzione del
servizio installato in Sessione 0. Nessuna ammissione R4
e nessun avvio PixInsight.

Eseguire `collauda-vincoli.py` con Python e `collauda.cjs`
con Node passando il SID interattivo. I due collaudi usano
le dipendenze congelate del trasporto, del token e della
named pipe nei loro percorsi originali.
