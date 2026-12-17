# BKL-046 · Calibrazione degli intervalli del profilo stellare v709

Usare le due coppie originarie v707 per stimare l'incertezza e le due coppie riservate v708 per valutarla. Fissare questo protocollo prima della nuova estrazione dei residui. La copertura nominale precedente è già nota.

Usare Gauss e Moffat v707. Per ciascuna coppia stimare il profilo sul blocco 1 per stelle con S/N almeno 20 in entrambe le immagini e lo zero point sul blocco 0. Estrarre residui sul solo blocco 2 e tenere le stelle misurate da tutti e tre i metodi. Per la verifica escludere l'unione degli ID Gaia con residui usati nella calibrazione degli intervalli. Una coppia richiede almeno 20 stelle per ciascuna partizione e almeno 20 stelle dopo l'esclusione per la verifica.

Valutare intervalli simmetrici per il log rapporto di flussi con tre ampiezze. Il riferimento usa 1,96 sigma diagonale. Lo scalare usa q sigma dove q è il quantile empirico corretto dei residui assoluti normalizzati. Il termine additivo usa 1,96 sqrt(sigma² + f²) dove f è il quantile corretto della minima dispersione addizionale che copre ogni residuo. Usare il massimo dei punteggi per ogni ID Gaia presente in due coppie di calibrazione e il rango ceil(0,95(n+1)). I parametri sono congelati prima di valutare i residui v708.

Per coppia riportare copertura osservata, semiampiezza mediana e punteggio medio d'intervallo a 0,05, con conteggio degli ID condivisi. Considerare i risultati descrittivi. Il campo è comune, la stima del profilo è condizionata e il raggruppamento per stella non dimostra scambiabilità dei residui.