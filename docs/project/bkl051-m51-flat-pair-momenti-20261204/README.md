# BKL-051 — Statistiche appaiate offline dei flat M51 L-Pro

Le cinque coppie adiacenti di CAL-SERIES-04 derivano dai dieci flat del 22 marzo 2026. Si verificano SHA-256 integrale, header, forma 2752 × 2160 e allegato UInt16 little-endian senza compressione prima della decodifica. Il confronto include l'intero frame e le nove regioni già fissate nel contratto.

Le medie delle differenze grezze vanno da −29,49 a +13,17 ADU. Le varianze di campione, ricavate dai totali interi, vanno da 262.370 a 262.839 ADU². Nessun valore è pari a 0 o 65.535 nei dieci frame. La scala moltiplicativa stimata su metà delle tessere, e valutata sull'altra metà, varia da 0,99919 a 1,00036. Le due stime per coppia differiscono al massimo di 0,0019 punti percentuali.

Applicare la scala riduce la varianza fino allo 0,080% o la aumenta fino allo 0,036%, a seconda della coppia. La correzione rimuove gran parte dello scarto medio globale, ma resta struttura regionale fino a circa 5 ADU nel residuo medio. La correzione di scala non spiega gran parte della varianza delle differenze. L'analisi non separa rumore di lettura, shot noise, termini spaziali o errori dei correttivi. Le regioni non sono controlli indipendenti e il risultato non qualifica guadagno fisico, rumore di lettura o applicabilità temporale.

Due esecuzioni hanno prodotto JSON identici su K:. SHA-256 `df1172703b5c92eb63bb198c61d5be86a62335caaa8d4d282d3c1f111dccade0`. Nessun avvio PixInsight, ammissione R4 o chiusura scientifica.
