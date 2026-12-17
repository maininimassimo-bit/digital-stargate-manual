# BKL-046. Trasferimento del confronto F606W alle pose ACS con gain 2

La posa breve non satura di G191B2B del programma 9661 resta il riferimento. Rileggiamo la coppia della stessa visita a gain 4 e aggiungiamo quattro FLT saturi a gain 2, due per ciascuna visita dei programmi 10054 e 10374. Le due pose 10054 sono le stesse già usate per il confronto con F658N e F660N. La registrazione intera usa le ali e scarta le colonne centrali. Si confrontano aperture con gli stessi pixel nelle due pose, fondo locale e correzione PAM. La calibrazione PHOTFLAM viene applicata ai tassi per confrontare i flussi.

| Programma | Scarto a 20 pixel, con DQ256 conservati | Scarto omettendo DQ256 solo nella posa satura |
|---|---:|---:|
| 9661, gain 4 | da −1,13% a −1,01% | da −57,63% a −57,51% |
| 10054, gain 2 | da −0,22% a +0,36% | da −14,38% a −13,79% |
| 10374, gain 2 | da −1,22% a +0,14% | da −27,47% a −15,13% |

Gli intervalli coprono le pose e i due anelli di fondo da 35–48 e 42–55 pixel. Tutte le pose a gain 2 restano entro il 2% usato come diagnostica. Nei tassi non scalati la differenza raggiunge −2,35%, prima della correzione di sensibilità. La propagazione dei soli ERR è circa 0,26 punti percentuali a gain 2. Il rapporto conserva anche le somme con esclusione simmetrica e i risultati a 5, 10 e 30 pixel.

La coppia 9661 riproduce il risultato storico. Le quattro pose a gain 2 condividono il riferimento breve, distano circa 70 o 548 giorni e differiscono anche per apertura strumentale e posizione. Il confronto verifica la somma registrata nella banda satura in questi casi. Non ricostruisce pixel fisici, non isola l'effetto del gain e non qualifica una ricomposizione tra bande. Nessun avvio PixInsight.

Riproduzione su DSG-Shared con Python 3.12, Astropy 7.2.0 e NumPy 2.3.5. Passare a misura.py la directory delle dipendenze, BKL046-G191B2B-F606W-9661-recupero-v1, BKL046-G191B2B-F606W-controllo-indipendente-v1, il protocollo e un nuovo percorso di rapporto. I sei FLT, la PAM e i rapporti precedenti vengono riletti per impronta. Le due esecuzioni hanno prodotto rapporti byte-identici.
