# BKL-046 MARS · Orientamento delle copie codificate nel callback SPFC

Il riferimento lega cinque valori float32 per campo alle coordinate ICRS calcolate dal WCS dei FITS codificati. Il test confronta quattro ipotesi di orientamento e due convenzioni per il centro del pixel. Accetta solo un riscontro univoco che coincida con la convenzione e la tolleranza fissate dal piano. Il limite di 0,05 secondi d'arco è usato esclusivamente nel collaudo simulato.

Il callback verifica le impronte del riferimento tramite il custode e controlla i campioni e le coordinate sulla stessa vista aperta per SPFC. Dopo la calibrazione e la rilettura dello XISF controlla ancora i campioni alle coordinate effettivamente legate a quella vista. Un riferimento alterato, un WCS mancante, valori diversi o una convenzione ambigua bloccano la sequenza.

Due repliche in Node hanno prodotto riscontri identici. Per ciascun campo la sonda ha riconosciuto otto convenzioni simulate e respinto cinque casi anomali. Il callback integrato ha superato 16 casi per campo. Il collaudo del callback riusa spfc.js e rileggi-spfc.js del pacchetto precedente. Serve ancora osservare la convenzione della build PixInsight durante un avvio ammesso, fissarla nel piano e verificare la custodia reale. [Dipendenze del callback SPFC](../bkl046-mars-ztf-callback-pjsr-20261204/README.md)
