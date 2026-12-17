# BKL-046 DECam V4. Verifica delle risposte dell’osservatore

Il broker protetto riceve la proposta della finestra, la confronta con la prenotazione R4 viva e determina l’identità del processo locale. Usa la named pipe Win32 già collaudata per collegarsi all’osservatore atteso. Verifica firma Ed25519, impronta della chiave, sfida e scadenza prima di inviare la conferma sulla pipe. Rilegge la prenotazione prima della conferma. Poi il firmatario verifica di nuovo la risposta nel proprio contesto prima di emettere il mandato di chiusura.

Su DSG-Shared, processi distinti hanno eseguito tre scambi validi usando una finestra Qt e la rilettura Win32. Una risposta riproposta e una firma alterata sono state respinte senza confermare lo scambio difforme. Un FILETIME errato dell’osservatore ha impedito il primo scambio. Un ulteriore controllo ha verificato il rifiuto del token ordinario all’ingresso protetto.

Il test usa una chiave effimera e una prenotazione simulata. L’ingresso attende ancora la qualifica del servizio ristretto in sessione 0 e l’abbinamento all’osservatore installato. Nessuna ammissione canonica e nessun avvio PixInsight.
