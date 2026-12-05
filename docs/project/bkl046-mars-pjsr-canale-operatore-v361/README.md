# BKL-046 · Canale tra padre PJSR e operatore v361

Il padre del testimone usa le pipe ereditate dall'operatore originale. Prima di usare un permesso controlla identità dell'operatore, sequenza, prenotazione e digest della richiesta. L'operatore verifica il permesso firmato e ricontrolla la prenotazione prima e dopo l'emissione. Registra una proposta di rilascio solo per un esito coerente con lo stesso avvio e la stessa finestra, dopo l'uscita a codice zero del processo padre.

Due collaudi con processi Node e Python distinti e chiavi Ed25519 temporanee hanno respinto sequenza errata, risposta difforme, esito modificato e perdita della prenotazione durante la firma. L'ingresso effettivo del padre ha respinto una richiesta iniziale con chiave duplicata. L'esito grafico usato dal collaudo del canale era sintetico. Il registro canonico è rimasto invariato. Il canale non invia il comando R4 di rilascio.
