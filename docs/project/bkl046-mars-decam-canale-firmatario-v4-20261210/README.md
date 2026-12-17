# BKL-046 DECam V4. Collegamento tra broker e firmatario

Il broker apre un sottoprocesso Node con due pipe ereditate. Il processo figlio riceve la catena già verificata a monte e interroga il broker per riscontri della prenotazione R4, materiali di avvio, osservazione grafica e consumo dell’autorizzazione. Il broker usa lo stesso lettore della prenotazione per controllare la continuità del collegamento con il launcher.

Il collegamento ammette una richiesta `START_NATIVE` e, a seguire, una `CLOSE_NATURAL`. Verifica ordine e correlazione degli scambi, limita dimensione e numero dei messaggi e respinge un secondo consumo nella stessa fase. Il firmatario verifica la prova dell’osservatore e firma secondo il contratto V4. Un errore invalida il collegamento per gli scambi successivi.

`serve_with_protected_worker` richiede il token del servizio e la configurazione SCM vincolata prima di avviare Node. Il firmatario verifica anche il token ereditato. Il chiamante deve fornire le letture canoniche e l’accesso all’osservatore dal servizio protetto. L’installazione deve custodire il codice e le dipendenze in una directory protetta.

Il collaudo usa processi Python e Node separati e una chiave Ed25519 effimera. Verifica gli scambi di avvio e chiusura, il rifiuto del permesso alterato e del doppio consumo e il rifiuto del token ordinario sia nel broker sia nel firmatario. L’installazione canonica e l’ammissione R4 richiedono ancora evidenza di produzione.
