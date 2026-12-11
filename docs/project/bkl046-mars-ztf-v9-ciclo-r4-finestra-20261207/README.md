# BKL-046 MARS/ZTF v9 — prova congiunta di finestra e R4

Il banco esegue il codice esatto del guardiano R4 su un registro isolato. Il controller crea e registra il padre, che rilegge l'autorità dal registro. Il padre avvia un testimone Qt, acquisisce direttamente il PNG della sua finestra e usa una trascrizione M20 di prova per richiedere un permesso Ed25519. Dopo una sola chiusura ordinaria verifica l'uscita dall'handle originale e deposita la prova. Il controller presenta RELEASE solo dopo l'uscita del padre e rilegge la ricevuta R4.

Una rilettura terminale alterata e una trascrizione riferita a un altro PID hanno prodotto il rifiuto terminale atteso con la finestra ancora aperta, senza registrare un intento di chiusura. In entrambi i casi R4 ha conservato la prenotazione della replica. Soltanto il testimone creato dal banco è stato rimosso dal codice di pulizia.

La prova usa PID, FILETIME, finestra, cattura e handle reali. I dati scientifici e le chiavi sono di prova. Restano il collaudo con il servizio ristretto di produzione, le revisioni del pacchetto completo e l'ammissione R4 per PixInsight. Nessuna modifica al registro canonico.
