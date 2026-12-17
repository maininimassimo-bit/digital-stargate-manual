# BKL-046 DECam V4. Consumo persistente dei mandati

Il broker protetto rilegge l’iscrizione registrata dal launcher Node e verifica lo SHA-256 restituito dall’acquisizione. Calcola lo stesso nonce del firmatario per ogni azione. Crea in esclusiva, sincronizza e rilegge un record NTFS che contiene l’azione, l’iscrizione e l’identità della prenotazione R4 e del padre originale.

Il broker rifiuta iscrizioni o prove modificate, cambi di identità e azioni fuori ordine. Prima della chiusura rilegge anche il record di avvio. Un file esistente, anche vuoto, occupa il nonce. Una scrittura incerta resta quindi tracciabile dopo l’uscita del processo. L’ingresso rifiuta funzioni esterne che sostituiscano la lettura dell’iscrizione o il consumo.

Il collaudo usa su O: il produttore Node dell’iscrizione e due processi Python indipendenti in contesa. Conferma una sola creazione, il rifiuto dopo l’uscita del processo, il trattenimento del record parziale e il rifiuto del token ordinario. La configurazione protetta deve fornire le identità NTFS delle due directory distinte. La qualifica del servizio in sessione 0 deve verificare la lettura dell’iscrizione e la scrittura limitata alla directory delle azioni. Nessuna modifica al registro canonico e nessun avvio PixInsight.
