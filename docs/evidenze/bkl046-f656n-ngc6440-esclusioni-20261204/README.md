# BKL-046 — Esclusioni fotometriche nelle visite riservate di NGC 6440

La diagnostica registra il primo controllo che esclude ogni sorgente e riproduce gli esiti delle due coppie riservate. Le 440 e 434 sorgenti comuni proiettate sono confermate con il WCS dei FITS completi. Il criterio di validità dei pixel combina scienza finita, errore finito e positivo e DQ uguale a zero.

| Esposizione | Sorgenti nel perimetro comune | Pixel mascherati o non validi nella ricerca del picco | Pixel mascherati o non validi nell’apertura intera | Ritagli utilizzabili per il profilo |
| --- | ---: | ---: | ---: | ---: |
| icaj07ocq | 440 | 118 | 110 | 156 |
| icaj08xwq | 440 | 117 | 118 | 124 |
| icaj12j0q | 434 | 129 | 113 | 120 |
| icaj13u1q | 434 | 121 | 131 | 116 |

I numeri per esposizione sono conteggi al primo controllo fallito. Non separano i bit DQ dai valori non finiti o dagli errori non validi. L’intersezione tra le immagini lascia 45 e 44 ritagli e, dopo la partizione spaziale, 11 e 14 stelle per stimare il profilo. Nessuno dei ritagli comuni è stato ulteriormente escluso dal requisito di rapporto segnale-rumore 20 in entrambe le esposizioni.

L’esito indica che la prossima selezione deve verificare la validità locale dei pixel nelle due immagini e il numero di ritagli comuni per gruppo. Le sole geometria e profondità nominale non quantificano il campione risultante. Due esecuzioni hanno prodotto lo stesso JSON. Nessuna prova nativa o chiusura scientifica.
