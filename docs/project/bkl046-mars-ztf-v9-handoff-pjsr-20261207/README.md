# BKL-046 MARS/ZTF — consegna al codice PJSR

Il padre produce una ricevuta con directory della prenotazione e tre impronte. L'adattatore PJSR rilegge i file con limiti di lunghezza, controlla il mandato, il piano risolto e l'impronta della libreria, quindi confronta prenotazione, sessione, descriptor, nonce, pipe e stadi con il mandato. L'ingresso scientifico viene chiamato una volta dopo la conferma del padre e dell'ammissione. Il padre continua a detenere gli handle fino all'uscita del processo originale.

Il test del padre usa file e handle Windows e una firma Ed25519 effimera. Nel test PJSR, i cinque controlli sul mandato, sul piano, sulla libreria, sul padre e sull'ammissione falliscono prima dell'apertura della pipe. Il caso nominale usa la libreria v9, una pipe Windows reale e quattro esportazioni XSPD del banco. I controlli sulla QE, sulla sostituzione prima della custodia e sul peer estraneo restano esercitati. Le API PJSR e gli stadi scientifici del banco sono simulati.

Restano da collegare il callback del padre al processo PixInsight effettivo, completare i collegamenti scientifici nativi, collaudare SCM e ottenere ARB, RQ e ammissione R4 per il pacchetto completo. Nessun avvio PixInsight o chiusura scientifica.
