# BKL-046 · Budget degli artefatti MARS DECam

L'ingresso PJSR della candidata v343 configura Gaia DR3/SP nello slot 221 e rilegge l'assegnazione. Scrive richieste, risposte e una ricevuta Gaia. Il supervisore aggiunge la schermata e i riscontri di chiusura. Questo ingresso non elabora le immagini Orion e M20.

Per la fase scientifica separata, i limiti del lettore v346 ammettono per campo fino a 80 MiB per lo XISF calibrato, 80 MiB per il modello, 1 MiB per la console e 32 KiB per il JSON. Riservare il massimo per entrambi i campi richiede 337.707.008 byte per i soli output. Il modello M20 è incluso nel budget come eventuale prodotto, senza presumere che sia emesso.

I due FITS pilota sono stati riletti dal loro ZIP e le due impronte SHA-256 coincidono con il descrittore. Misurano 33.517.440 byte ciascuno. Con una copia locale di entrambi gli ingressi, il budget parziale sale a 404.741.888 byte. Il volume O aveva 230.862.848 byte disponibili. Il margine mancava già per il budget dei soli output.

I massimi del lettore sono limiti di accettazione. La stima esclude i temporanei di PixInsight, i log, la schermata, l'archiviazione e il margine del filesystem. Il picco nativo e la soglia operativa restano da qualificare. Nessuna prova nativa, ammissione o chiusura scientifica in questo riscontro.
