# Verifica geometrica al bordo di DECam S12

La verifica su tre immagini grezze e sulle rispettive InstCal ha sondato due fasce su ciascun lato, escludendo gli angoli e il pixel esterno non valutabile con la differenza a cinque punti. Il protocollo a passo due seleziona il ritaglio di un pixel senza ribaltamenti in tutti i 18 settori misurabili. Gli altri sei settori, sui lati Y nella fascia 1–15, restano sotto il minimo di 100 punti.

Un controllo supplementare campiona anche i punti saltati dal passo due e conserva gli stessi criteri. Tutti i 24 settori confermano il ritaglio. Le correlazioni vanno da 0,9919 a 0,9993. Il controllo copre le tre esposizioni di riferimento senza qualificare i vertici, il pixel esterno o le pose bersaglio.

Nei sei dome flat, 287.367 pixel della fascia grezza esterna di 16 pixel sono stati esclusi dal taglio diagnostico a 30.000 ADU pur avendo segnale positivo dopo overscan. Di questi, 146.651 raggiungono il valore numerico SATURATA/B prima della sottrazione e 142.037 lo raggiungono dopo. Le soglie lette sono 46.994 e 47.770 ADU. Entrambi i conteggi sono riportati perché questo confronto non qualifica la convenzione di applicazione della soglia. Restano da verificare la linearità e il P95 della fascia intera.

Tutti e tre i controlli hanno prodotto il medesimo JSON nelle rispettive repliche. Nessuna prova nativa e nessuna chiusura scientifica.
