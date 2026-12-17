# BKL-046 MARS DECam v4 · ciclo di replica con la pipe dei mandati

Il banco compone il trasporto Win32 v4 con la sessione integrata
e l'adattatore FD3 installato. Le richieste START_NATIVE e
CLOSE_NATURAL ricevono mandati firmati con chiavi di prova
protette da DPAPI CurrentUser. Il client verifica i mandati
prima di confermarli al broker. Il banco conserva i riscontri
dei processi e della prenotazione di replica.

Nel ciclo valido il testimone grafico si chiude normalmente.
Tre ricevute di elaborazione simulata sono rilette e il
rilascio avviene una sola volta, dopo l'uscita verificata del
testimone e del padre originale. Con il riuso della prova
grafica il broker riceve solo la conferma di avvio. Nessun
mandato di chiusura viene emesso, la richiesta alla finestra
non parte e il custode conserva la prenotazione di replica
fino alla pulizia del banco.

Due sessioni isolate hanno riprodotto questi invarianti con
prenotazioni distinte. `verifica.py` controlla le impronte del
terminale e verifica le condizioni di rilascio o trattenimento.
Le prove utilizzano il contesto interattivo per il broker e
un produttore scientifico simulato. La qualifica del servizio
installato in Sessione 0 e l'autorizzazione di produzione
restano aperte. Nessuna ammissione canonica e nessun avvio
PixInsight.

Per riprodurre, usare Node su DSG-Shared e passare a
`collauda.cjs` i percorsi assoluti dell'archivio
`launcher-sorgenti.zip`, del Python del firmatario, il SID
interattivo e la directory del pacchetto di test con
`tools/scientific_transients/native_read_locks.py`. Il banco
verifica le impronte dei componenti e usa le dipendenze congelate
già richieste dalla sessione v4.
