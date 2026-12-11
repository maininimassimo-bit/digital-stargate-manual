# BKL-046 MARS DECam v4 · collegamento della sessione ai mandati

Il collegamento fornisce a `runSession` la funzione `makeSigner` del
client DECam. Un solo processo Python gestisce i due messaggi sulla
named pipe Win32. Tiene gli handle del processo Node chiamante e
del processo server, verifica PID, FILETIME, sessione e immagine,
e ripete il controllo d'identità durante ogni scambio. In
produzione richiede il server in Sessione 0.

Il client Node verifica la firma, l'azione e la continuità R4
prima che il ponte scriva la conferma sulla pipe. Il collegamento
si chiude su verifica negativa, scadenza, annullamento o errore
del ponte. Dopo un errore il client respinge altri invii.
Il chiamante deve usare l'identità del server riesaminata dal
supervisore e attendere la disponibilità della pipe per ogni
azione. Il broker deve riconoscere il PID del ponte per l'intera
sessione.

Due esecuzioni su DSG-Shared, con processi distinti e named pipe
reale, hanno confermato START_NATIVE e CLOSE_NATURAL. Una firma
alterata e un PID cliente respinto hanno dato zero conferme e
nessuna ritrasmissione. Il banco ha usato chiavi effimere e un
server di replica nel contesto interattivo. La verifica della
Sessione 0 con il servizio installato e la composizione del
launcher con i ruoli reali restano da qualificare. Nessuna
ammissione canonica e nessun avvio PixInsight.

Per riprodurre, usare il Node congelato su DSG-Shared, passando
a `collauda.cjs` il SID dell'account interattivo che esegue il
banco. Conservare le dipendenze v4 come directory sorelle.
