# BKL-046 · Propagazione della covarianza empirica nei due metodi CFA

Il banco riusa i 42 siti e gli operatori lineari a scala uguale delle geometrie WFC3 UVIS1/2 e ZTF Orione, con mosaico RGGB sintetico. Le aperture hanno lo stesso supporto tra deposito CFA diretto e debayer bilineare seguito dal deposito. Il programma riproduce le varianze del precedente modello diagonale prima di applicare la covarianza empirica.

Le matrici empiriche derivano dalle differenze delle stesse coppie di calibratori ZWO e Canon, divise per radice di due. Si selezionano riquadri 13×13, con origine per parità e una griglia fissa da 14 pixel. I riquadri sono ammessi per intero usando maschere stimate senza la coppia misurata. Si centrano le differenze per parità nel ritaglio di calibrazione e si sottrae la media tra riquadri per ciascuna posizione relativa. Ci sono 3441–5513 riquadri per origine e regime. Le quattro origini condividono campioni e i riquadri della stessa posa possono essere dipendenti. La propagazione applica la matrice piena per esposizione, assumendo esposizioni indipendenti. Il confronto diagonale conserva le stesse varianze per singolo pixel grezzo.

| Canale | Rapporto debayer/CFA con matrice piena, intervallo delle 12 mediane | Intervallo sui 168 casi |
| --- | ---: | ---: |
| R | 0,708–0,741 | 0,616–0,798 |
| G | 0,826–0,839 | 0,627–0,869 |
| B | 0,706–0,737 | 0,565–0,786 |

La varianza con debayer anticipato rimane inferiore in tutti i 168 casi per canale con entrambi i modelli di rumore. Il risultato riguarda soltanto la componente rappresentata dalle pose scure sui due insiemi di calibratori, trasferita su geometrie con Bayer sintetico. Non include rumore di fotoni della sorgente, risposta fotometrica o bias. Restano aperti la verifica con geometrie CFA osservate e il confronto nativo.

Riproduzione con Python 3.12. Passare a `propaga.py` la radice dei banchi verificati, il runtime scientifico, le DLL del runtime, le directory dei FITS WFC3 e ZTF e un nuovo percorso JSON. Due esecuzioni hanno prodotto lo stesso SHA-256 1e7f427e76922f0d9bb852eb83f48dced472422c4aa6316f12bd40afcba756aec. PixInsight è rimasto chiuso.
