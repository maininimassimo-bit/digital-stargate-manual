# BKL-046 · IC 1805 · Fondo Pan-STARRS1 e IGAPS

Il confronto risponde al requisito di un riferimento indipendente per il fondo diffuso MARS DR2. Le misure sono state eseguite offline su DSG-Shared, su quattro pose Pan-STARRS1 r di notti distinte e su due visite IGAPS r. Resta da caratterizzare la risposta del fondo alla pipeline e alla differenza di banda.

## Copertura e maschere

Le due skycell Pan-STARRS1 2459.028 e 2459.038 coprono geometricamente tutti i 1.089 punti della griglia pilota. A 5 arcsec di raggio rimangono 126 punti validi in tutte e quattro le notti. Sono state usate le maschere integrali. In quattro ritagli esaminati, il servizio ha restituito NaN al posto degli zeri validi della maschera integrale, conservando i valori finiti dei pixel contrassegnati. La giunzione tra skycell è stata confrontata sulle stesse esposizioni e il 90º percentile dello scarto assoluto a 5 arcsec era compreso tra 0,0040 e 0,0172 conteggi al secondo. [Servizio immagini MAST](https://outerspace.stsci.edu/spaces/PANSTARRS/pages/298812251/PS1%2BImage%2BCutout%2BService) · [Maschere PS1](https://outerspace.stsci.edu/spaces/PANSTARRS/pages/298812349/PS1%2BMask%2BImage)

## Trasferimento spaziale tra strumenti

A 5 arcsec di raggio, 109 punti superano i controlli in tutte e sei le esposizioni. Il coseno fra forme centrate rispetto alla mediana varia tra 0,40 e 0,63 per le coppie Pan-STARRS1–IGAPS. Dopo l'adattamento di un piano spaziale sui soli dati di addestramento, l'aggiunta di un contributo dal residuo della posa sorgente riduce l'RMSE sui blocchi riservati del 4,7–23,8% in tutte le 32 combinazioni di coppia, direzione e allineamento dei blocchi. Le combinazioni riusano le stesse sei esposizioni.

Il risultato sostiene la presenza di struttura spaziale condivisa nel sottocampo. La sottrazione del cielo della pipeline Pan-STARRS1 può attenuare le strutture diffuse. Restano aperte la risposta alle scale considerate da MARS, la risposta di banda, il fondo assoluto e la qualifica del riferimento esterno. Zero avvii nativi e zero chiusure scientifiche in questo incrementale. [Riduzione Pan-STARRS1, Waters et al.](https://doi.org/10.3847/1538-4365/abb82b)

## Impronte delle evidenze interne

| Evidenza | SHA-256 |
| --- | --- |
| Giunzione Pan-STARRS1 | `18910a38901ade6967c4aa0fd77a38a8ea75c913b77046c7041eed18b10f9ba4` |
| Trasferimento PS1–IGAPS | `051c2c9f34f82cf46fb3f95acc55fb54781c4e905548bff44f6eff5c5f8dc60a` |
| Controllo con piano spaziale | `3b92d0070cbfb229f15af39abf7b649d6a39cd2750be2ef766229faf50223b20` |

L'aggiornamento contiene testo e risultati aggregati. I FITS, le maschere e i cataloghi restano nell'archivio di riproduzione. La consegna integrale v571 e la conoscenza v1.146 conservano il proprio perimetro di distribuzione.
