# BKL-046 · Copertura e flusso per i quattro pattern Bayer

Il controllo usa intersezioni Square calcolate con frazioni esatte e una griglia di 16 × 16 pixel di uscita a passo 0,5 pixel nativi. Confronta quattro pose coincidenti, quattro fasi a mezzo pixel, due posizioni ripetute su un asse e quattro posizioni distinte nelle celle CFA. I pattern sono RGGB, BGGR, GRBG e GBRG. Le 288 combinazioni includono due pixfrac, pesi uguali o diversi e l’esclusione della quarta posa.

Con pixfrac 1, pesi uguali e tutte le pose presenti, la copertura è identica nei quattro pattern.

| Strategia | R | G | B |
| --- | ---: | ---: | ---: |
| Quattro pose coincidenti | 25% | 50% | 25% |
| Griglia di fasi a mezzo pixel | 56,25% | 87,5% | 56,25% |
| Due posizioni su un asse | 50% | 100% | 50% |
| Quattro fasi CFA distinte | 100% | 100% | 100% |

Con quattro fasi CFA presenti, i due segnali rettangolari di riferimento mantengono il 100% del flusso integrato nei tre colori, anche con pesi diversi. Togliendo la quarta posa, R e B conservano entrambi il 75% di copertura, ma per il segnale compatto il flusso ricostruito nei pixel coperti va dal 33,33% al 100%, secondo colore e pattern. I pixel mancanti non vengono imputati. Variazioni di peso e copertura sono registrate separatamente nel JSON.

Il risultato riguarda geometrie traslate, risposta uniforme sul pixel, due profili rettangolari e kernel Square. Non copre altri kernel, rumore del rivelatore o misure PixInsight native.

Riproduzione con Python 3.12. Passare a verifica.py una cartella di uscita vuota.
