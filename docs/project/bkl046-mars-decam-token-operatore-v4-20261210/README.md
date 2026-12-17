# BKL-046 MARS DECam v4 · controllo del token prima della custodia

Il controllo legge il token primario del processo. Richiede
l'account del servizio operatore esatto, lo stesso SID fra i
SID restrittivi e la Sessione 0 sia nel token sia nel processo.
Rifiuta un thread che usa un token di impersonazione. Il punto
di ingresso alla custodia mantiene il legame con il PID
pubblicato da SCM e ricontrolla il token e la configurazione
operativa. [Struttura del token Windows](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ne-winnt-token_information_class)

Su DSG-Shared, il controllo ha respinto l'account interattivo
prima dell'accesso alla custodia. Ha anche letto un token
ristretto creato da Windows per lo stesso account interattivo
e lo ha respinto perché estraneo al servizio. Il banco ha
usato quel token solo come dato. Sei prove aggiuntive hanno
respinto SID, sessione, tipo di token o restrizioni difformi.

Il token operativo installato resta da osservare quando
il servizio sarà configurato e autorizzato in Sessione 0.
La prova non ha aperto la custodia, avviato servizi, chiesto
ammissione R4 o avviato PixInsight.

Eseguire `collauda.py` su DSG-Shared con il Python congelato.
Il modulo `token_operatore.py` usa il lettore SCM del fascicolo
`BKL046-MARS-DECam-Legame-SCM-V4-20261210`.
