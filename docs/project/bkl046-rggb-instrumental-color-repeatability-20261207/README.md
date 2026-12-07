# BKL-046 · Ripetibilità del colore strumentale nei mosaici RGGB

Il banco riusa i mosaici di M8–M20 e IC 1805, le calibrazioni A/B e le rispettive metà interlacciate. Il confronto usa gli stessi pixel d'apertura e dello sfondo per entrambi i canali, i metodi e le metà. Mantiene la griglia da mezzo pixel, i depositi da 0,8 pixel, l'apertura di raggio 6 e il fondo affine nell'anello 9–12. La copertura comune richiesta è almeno 95% in entrambe le regioni. Il colore strumentale è −2,5 log10(F_canale/F_verde). Si conservano solo flussi positivi e si registrano i casi esclusi.

| Campo e colore | Stelle per calibrazione | P90 del disaccordo tra metà con CFA diretto, A/B | Con debayer anticipato, A/B | Spostamento mediano del colore debayer meno CFA, A/B |
| --- | ---: | ---: | ---: | ---: |
| M8–M20 R−G | 44 | 54,32 / 53,68 mmag | 54,68 / 54,97 mmag | +2,66 / +1,97 mmag |
| M8–M20 B−G | 44 | 27,22 / 28,16 mmag | 30,85 / 31,17 mmag | +6,95 / +6,89 mmag |
| IC 1805 R−G | 31 | 36,98 / 38,36 mmag | 36,51 / 43,01 mmag | +5,57 / +5,46 mmag |
| IC 1805 B−G | 31 | 41,25 / 33,27 mmag | 33,72 / 32,23 mmag | +8,20 / +8,02 mmag |

Il miglioramento di ripetibilità del flusso blu misurato in precedenza non si trasferisce al rapporto blu/verde in M8–M20. IC 1805 mostra un miglioramento in B−G in entrambe le calibrazioni. Lo spostamento tra i metodi descrive la sensibilità del colore strumentale alla ricostruzione. Restano aperti il confronto con un riferimento spettrofotometrico, la calibrazione del colore assoluto e il trasferimento nativo.

Riproduzione con Python 3.12. Passare a `colori-strumentali.py` la radice con i banchi verificati, la directory del runtime scientifico, la directory delle DLL e un nuovo percorso JSON. Due esecuzioni hanno prodotto lo stesso SHA-256 18492cda511993e7387d6737b9d3bd55bbb15d1c8976645c1fd964d744eeadef. PixInsight è rimasto chiuso.
