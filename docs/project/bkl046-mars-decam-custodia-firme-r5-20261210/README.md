# Custodia DPAPI delle ricevute DECam R5

L'adattatore lega ciascun tipo di ricevuta al proprio ruolo ARB, RQ, Deployment od Operatore. Il controllo installato verifica il token ristretto in Sessione 0, l'identità del processo SCM, il comando atteso per la richiesta e il legame con il processo Node. Prima di aprire la chiave il firmatario verifica l'autorizzazione, il consumo della richiesta e la prova pubblica d'identità. Dopo l'apertura ricontrolla l'autorizzazione e verifica la firma ottenuta.

Su DSG‑Shared abbiamo usato DPAPI reale con chiavi Ed25519 effimere. La catena ottenuta è stata verificata. I quattro controlli di ruolo hanno respinto il token ordinario. Una richiesta per il ruolo sbagliato o senza prova di consumo è stata respinta prima dell'accesso alla chiave.

Restano il dispatcher SCM per queste ricevute e il collegamento al registro che autentica gli esiti indipendenti. Nessuna chiave di produzione è stata aperta.
