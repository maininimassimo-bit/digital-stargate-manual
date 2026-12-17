# BKL-046 · Canale autenticato del padre IGAPS

L'operatore comunica con il padre originale su pipe ereditate. Il padre convalida firma Ed25519, soggetto, nonce, richiesta, prenotazione, numero di sequenza e stato. Rilegge il registro R4 sulla stessa prenotazione mediante handle Windows mantenuti aperti. Le azioni consentite sono apertura, avvio, selezione, consegna, acquisizione con chiusura e conclusione dopo rilettura dell'archivio.

Il collaudo usa l'adattatore R4 e il coordinatore installati, con lo shim che limita il coordinatore a un registro replica. Il padre viene legato con FD3 e avvia un testimone WinForms. Il caso positivo usa sei azioni firmate, verifica il frame e l'uscita sullo stesso handle e ottiene il rilascio replica dopo l'uscita del padre. I casi di sequenza e firma errate tengono la prenotazione senza avviare il testimone. Il caso con archivio respinto tiene la prenotazione anche dopo l'uscita GUI. Il testimone riceve un comando inerte. Il sigillo e la ricevuta d'archivio sono simulati.

L'entry di prova è distinta dal canale e rifiuta il registro canonico. Il launcher di produzione dovrà configurare l'entry iniziale con dipendenze, chiave di fiducia, destinazioni del deposito e capacità di avvio ammesse. Resta da qualificare l'applicazione reale dopo revisione e ammissione. Nessun avvio PixInsight.
