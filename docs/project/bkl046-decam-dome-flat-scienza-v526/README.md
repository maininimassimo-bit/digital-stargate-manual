# Predizione della risposta InstCal DECam S12 con dome flat grezzi

Su sei esposizioni scientifiche si confrontano i prodotti grezzi e InstCal della stessa posa con geometria verificata nella fascia 16–64 pixel. La stima del fattore locale usa differenze spaziali a cinque punti su blocchi da 16 pixel. Si confrontano un modello costante, l'inverso del dome flat medio della stessa notte e l'inverso di quel flat ruotato entro ciascun amplificatore. Si stima un solo fattore scalare per amplificatore e modello nei blocchi centrali di addestramento. Gli stessi blocchi validi sono usati da tutti e tre i modelli.

Nella fascia 16–64 pixel, il flat della notte produce un P95 dal 3,24% al 4,15%, contro il 5,08–5,66% del modello costante e il 5,40–6,07% del flat ruotato. Migliora entrambi i controlli in tutti i 12 fit delle sei esposizioni. La copertura comune va dal 96,8% al 99,4%. I fit riusano tre notti, due esposizioni per notte e le metà complementari del centro.

I risultati verificano il potere predittivo nel dominio provato. Restano aperti la provenienza delle calibrazioni applicate a InstCal, il contributo causale del flat fisico, la fascia 0–16 pixel e la prova nativa con PixInsight. Nessuna correzione è stata applicata ai file scientifici. Due esecuzioni hanno prodotto lo stesso JSON.
