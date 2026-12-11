# BKL-046 · Autorità del controller MARS/ZTF sotto custodia

Il controller configura il bridge con il soggetto firmato mentre mantiene aperti il manifest, i membri del launcher, il runtime Node e gli ingressi vincolati. Lo stesso processo Node resta attivo dal controllo delle firme al consumo del mandato e al collegamento della prenotazione. Prima e dopo il consumo e il collegamento il chiamante riconferma la custodia.

In replica, il controller ha consumato un mandato con firme di prova e lo ha collegato ai record emessi dalla copia esatta del coordinatore installato. Un altro processo Node ha verificato il legame con la stessa richiesta e il PID originale. Sono stati respinti una ricevuta RQ difforme, il riuso e un claim alterato. Il coordinatore ha rilasciato la prenotazione solo dopo l'uscita del testimone. Due esecuzioni hanno prodotto lo stesso riscontro. Il test usa il rilevamento dei processi incluso nel codice R4 e lascia PixInsight chiuso.

Il collaudo usa un registro isolato e termina con un testimone. Rimangono da collegare e revisionare il padre della sonda e i canali del servizio di firma, con mandato operativo. Riferimenti del codice riusato nel repository, cartelle bkl046-mars-orientamento-preflight-20261208 e bkl046-mars-orientamento-custodia-20261208.
