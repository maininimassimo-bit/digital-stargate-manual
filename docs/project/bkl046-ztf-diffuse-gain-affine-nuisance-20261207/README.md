# BKL-046 · Scale diffuse, guadagno e fondo affine su ZTF

Il banco riusa le otto immagini e le otto maschere del confronto tra notti ZTF. La griglia da 64 px e il supporto comune DQ riproducono il precedente risultato a due coefficienti. La prova estende il modello a quattro coefficienti, seno e coseno per il fondo additivo e per la componente moltiplicativa. Le colonne del guadagno sono scalate con i livelli di cielo osservati. I periodi sono 128, 512, 2048 e 8192 px, agli angoli 0°, 45° e 90°. Si confrontano la matrice originale, la proiezione che rimuove una costante per notte e quella che rimuove un piano affine per notte. La prova riporta anche l'omissione di ciascuna notte.

Valori per le onde diagonali. La norma additiva residua è il rapporto dopo/prima della proiezione affine. Il rapporto singolare usa il minimo dopo la proiezione diviso per il massimo prima della proiezione. In questo modo una matrice può essere a rango pieno anche quando conserva poco segnale.

| Campo | Periodo | Norma additiva residua | Rapporto singolare |
| --- | ---: | ---: | ---: |
| Orione, 1187 celle | 512 px | 99,96% | 0,2852 |
| Orione, 1187 celle | 8192 px | 15,16% | 0,00982 |
| M20, 56 celle | 512 px | 95,85% | 0,1132 |
| M20, 56 celle | 8192 px | 2,52% | 0,00079 |

Nel caso diagonale a 512 px, l'omissione di una notte può portare il rapporto singolare di M20 a 0,00427. Le onde a 128 px parallele agli assi perdono una quadratura sul reticolo da 64 px e il rango resta due anche con illuminazione variabile. Il controllo a illuminazione uniforme verifica la degenerazione tra fondo e guadagno. Il controllo a ±5% verifica il rango atteso considerando il campionamento. I rapporti usano modelli deterministici sulle celle realmente osservate. Le incertezze formali riportate nel JSON sono per rumore unitario indipendente sulle celle. La misura del guadagno del sensore, la calibrazione indipendente dell'illuminazione, la covarianza empirica e il comportamento nativo restano aperti.

Riproduzione con Python 3.12. Passare a `misura.py` la directory delle acquisizioni v3 e dei ritagli, la directory del precedente banco tra notti, la directory del runtime scientifico e un nuovo percorso JSON. Due esecuzioni hanno prodotto lo stesso SHA-256 ba1a79ec055989bf20981853ad60913726173afb63bb7243b161cb5f6bce3f49. PixInsight è rimasto chiuso.
