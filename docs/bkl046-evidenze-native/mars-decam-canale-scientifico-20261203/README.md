# BKL-046 — canale firmato del processo padre DECam

Il processo padre Python invia al controller Node richieste correlate per riserva, sequenza, comando e hash. L’emissione è distinta dal consumo sia per l’avvio sia per la chiusura. Il controller verifica di nuovo il vincolo al padre dopo la risposta del firmatario. Una scadenza interrompe l’attesa e invalida il canale. L’esito viene registrato solo dopo il consumo del permesso di chiusura e la verifica della prova d’uscita.

Sono stati verificati sette casi con pipe reali Node/Python, PID del testimone confrontato sul canale e firme Ed25519 temporanee. Sono stati respinti riuso, risposta alterata, perdita del vincolo, scadenza del firmatario, esito anticipato e ricevuta sostituita dopo l’emissione.

Il collaudo usa osservazioni simulate per ricevuta, finestra e uscita e firme temporanee. La decisione locale di registrare l’uscita non invia un comando al coordinatore. Il servizio di firma effettivo, i controlli in produzione e l’ammissione canonica restano da qualificare.
