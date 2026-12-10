# BKL-046 MARS DECam v4 · attesa della named pipe tra i mandati

Il ponte attende fino a due secondi l'istanza locale della
pipe. Durante l'attesa mantiene i controlli su SCM e sui
processi. Può riprovare l'apertura soltanto finché il canale
è assente o occupato e prima di inviare la richiesta. Dopo
l'apertura verifica il PID del server e invia il mandato una
sola volta. La scadenza complessiva dello scambio è di otto
secondi. [Riferimento Windows per WaitNamedPipeW](https://learn.microsoft.com/en-us/windows/win32/api/namedpipeapi/nf-namedpipeapi-waitnamedpipew)

Il primo collaudo ha introdotto una pausa reale prima
dell'istanza di avvio e una prima dell'istanza di chiusura.
Il server ha ricevuto entrambe le richieste una sola volta.
Una pipe assente ha restituito l'errore di scadenza prima
della verifica di qualunque risposta. Nel collaudo con il
client dei mandati, avvio e chiusura sono riusciti anche con
l'apertura ritardata. Firma alterata, PID estraneo e deriva
del registro hanno dato zero conferme.

Il banco opera con processi di replica nella sessione
interattiva e chiavi effimere. La verifica con il servizio
installato in Sessione 0 resta aperta. Nessuna ammissione
R4 e nessun avvio PixInsight.

Eseguire `collauda-attesa.py` con Python e
`collauda-ponte.cjs` con Node, passando a entrambi il SID
interattivo di DSG-Shared. Conservare le dipendenze congelate
del broker operatore e del legame SCM nei percorsi esistenti.
