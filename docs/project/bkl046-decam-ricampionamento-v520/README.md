# Effetto del ricampionamento sui residui DECam S12

Le cinque coppie e i dieci fit delle prove v512 e v519 sono stati ricalcolati dopo aver verificato la baseline. Il confronto tra vicino più prossimo e interpolazione bilineare usa gli stessi campioni. I quattro pixel di riferimento dello stencil e il pixel bersaglio devono essere validi e avere DQ zero. Il fit mantiene la stessa procedura robusta e le stesse regioni di addestramento. Con la maschera comune si perdono al massimo due blocchi per confronto nella fascia 0–64 pixel.

Il passaggio al ricampionamento bilineare sposta il rapporto P95 bordo/centro al massimo di 0,034. Nessuno dei dieci fit attraversa la soglia uno. Nella coppia del programma 2021A-0923 il rapporto resta sotto uno anche con il ricampionamento bilineare, fra 0,951 e 0,973. I due metodi mantengono quindi la stessa direzione del confronto in questa selezione, inclusa l'inversione rispetto agli altri programmi.

Due esecuzioni hanno prodotto lo stesso JSON. Il controllo riguarda il ricampionamento sulle immagini calibrate e non attribuisce l'effetto al flat fisico.
