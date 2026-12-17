# BKL-046 · Errore quadratico CFA con covarianza empirica delle pose scure

Il calcolo accoppia gli stessi 42 siti RGGB del precedente banco di bias con le matrici empiriche derivate dai calibratori ZWO e Canon. Prima del confronto riproduce l'errore del modello precedente. Per ciascun metodo, l'errore quadratico medio in ADU² è la somma del bias quadratico del profilo, della varianza delle pose scure propagata e di un termine indipendente di shot noise della sorgente. Le tre ipotesi di guadagno sono 0,25, 1 e 4 elettroni/ADU e non derivano da una misura del guadagno. La scala in ADU moltiplica il profilo unitario sintetico. La matrice diagonale di confronto conserva gli stessi valori diagonali della covarianza empirica d'ingresso. Il rapporto è errore del debayer anticipato diviso per errore del deposito CFA diretto.

| Scala del profilo | R, rapporto fra mediane | G, rapporto fra mediane | B, rapporto fra mediane |
| --- | ---: | ---: | ---: |
| 4 ADU | 0,716–0,756 | 0,828–0,853 | 0,712–0,740 |
| 16 ADU | 0,742–0,883 | 0,851–0,978 | 0,728–0,825 |
| 64 ADU | 0,994–2,768 | 1,092–2,636 | 0,946–2,182 |
| 256 ADU | 2,652–13,109 | 2,617–9,741 | 2,257–11,060 |

Gli intervalli coprono le mediane delle tre geometrie, quattro modelli di calibratori e tre ipotesi di guadagno. A 4 ADU il debayer anticipato ha errore minore in tutti i 504 casi per canale. A 256 ADU il deposito CFA diretto ha errore minore in tutti i casi. A 64 ADU, sostituire la diagonale con la matrice piena cambia la preferenza in 5 casi per R, 2 per G e 6 per B. I casi condividono siti e pose di calibrazione. La scala di transizione è condizionata al profilo, all'apertura e alle ipotesi sul guadagno. Restano aperti i termini di covarianza tra colori, la calibrazione del guadagno e il trasferimento scientifico nativo.

Riproduzione con Python 3.12. Passare a `errore-quadratico.py` il rapporto JSON del banco bias-varianza, il rapporto della propagazione empirica e un nuovo percorso JSON. Due esecuzioni hanno prodotto lo stesso SHA-256 c6b163064fcc249de55e29d3c171fc7eebbcab984f428e080ed7a44748714267. PixInsight è rimasto chiuso.
