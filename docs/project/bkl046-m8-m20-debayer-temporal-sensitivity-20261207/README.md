# BKL-046 · Sensibilità alle pose nel confronto CFA su M8–M20

Sulle 14 pose RGGB calibrate si esclude, a turno, una delle sette coppie adiacenti, una posa per ciascuna metà della sequenza interlacciata. Centro, geometrie, calibrazioni, maschere originali, pesi, metodi di ricostruzione e fotometria restano fissati. La prova ricalcola i depositi a partire dagli stamp FITS e verifica i flussi originali sul supporto originario contro il rapporto di riferimento.

Il supporto comune a tutte le esclusioni, a entrambe le metà e a entrambi i metodi, conserva 3 stelle su 44 misurabili nella baseline nel rosso e nel blu e 52 su 53 nel verde. Per rosso e blu, questo insieme è troppo ridotto per attribuire il comportamento del P90 al campione originario. Il rapporto conserva i singoli casi esclusi e il motivo.

L'analisi per singola esclusione usa il supporto comune al caso completo e al caso ridotto, in entrambe le metà e per entrambi i metodi. La coorte è quindi costante entro il confronto di una coppia e può cambiare fra coppie. I valori sono l'intervallo, in punti percentuali, di P90 debayer anticipato meno P90 CFA diretto fra le sette esclusioni. Valori negativi indicano minore disaccordo fra le due metà.

| Canale | Stelle per esclusione | Completo A | Ridotto A | Completo B | Ridotto B |
| --- | ---: | ---: | ---: | ---: | ---: |
| R | 21–39 | +0,054 a +1,577 | −1,255 a +2,438 | +0,265 a +1,534 | −1,204 a +2,468 |
| G | 52–53 | +0,151 a +0,160 | −0,061 a +0,204 | +0,125 a +0,127 | +0,012 a +0,286 |
| B | 21–39 | −0,442 a −0,095 | −0,237 a +0,103 | −0,459 a −0,065 | −0,248 a +0,044 |

Nel blu il vantaggio della baseline completa rimane su tutti e sette i supporti comuni. Dopo l'esclusione, cambia segno in tre casi su sette in ciascuna calibrazione. La riduzione delle pose può quindi cambiare il verso dell'effetto anche a parità di supporto entro la coppia. Il risultato è condizionato al disegno fisso di questa sequenza. Sono ancora aperte la replica temporale su un'altra sequenza e la validazione nativa.

Riproduzione con Python 3.12 e pacchetti già usati nella baseline. Avviare `sensibilita-temporale.py INPUT_ROOT NUOVO_RAPPORTO`. Il JSON decompresso ha SHA-256 10bc299fe2ad05931f125b86a1cae9fae4de7cd9ccf07e4537a8a4427ae0ac71, identico in due esecuzioni. PixInsight è rimasto chiuso.
