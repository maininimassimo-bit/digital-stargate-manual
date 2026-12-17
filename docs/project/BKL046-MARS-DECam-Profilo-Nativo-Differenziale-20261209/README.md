# BKL-046 MARS DECam · profilo prima delle fasi scientifiche

Il renderer include nello script le impostazioni Gaia e il riferimento alla curva DECam del piano. Le impronte delle esportazioni sono prodotte dal processo dopo l'avvio. L'ingresso PJSR rilegge il roster Gaia, verifica il catalogo filtri iniziale e quello risultante dal merge e attende la conferma del padre. Solo dopo lega le impronte delle esportazioni alle tre fasi di Orione.

Il collaudo del bundle ha rifiutato sei casi, fra cui il catalogo inserito prima dell'avvio, un roster Gaia difforme, risposte alterate, perdita dell'ammissione e conferma mancante. In un secondo collaudo, su una pipe Windows con il client Qt originale, il verificatore Python ha accettato il primo messaggio SPFC solo dopo la verifica delle esportazioni. Ha respinto il merge incompleto e la sostituzione del digest Gaia nella ricevuta di calibrazione.

Le API Gaia e FilterManager sono state simulate. Il catalogo di fabbrica e la curva di riferimento sono stati riletti dai file effettivi. Le nuove impronte del bundle e del frammento devono entrare nella stessa catena di avvio e revisione. Restano da verificare il profilo nel processo PixInsight effettivo e la produzione scientifica dopo ammissione R4.
