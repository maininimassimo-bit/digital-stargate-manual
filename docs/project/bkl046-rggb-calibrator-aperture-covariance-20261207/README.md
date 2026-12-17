# BKL-046 · Varianza d’apertura nei calibratori RGGB prima del debayer

Il banco rilegge FITS ZWO di M8–M20 e CR2 Canon di IC 1805 con gli SHA-256 già fissati per contenitori e membri. Le pose sono accoppiate in ordine temporale senza riuso della stessa posa entro un gruppo. Nei file Canon etichettati come bias, la posa da 60 secondi è esclusa dal gruppo omogeneo da 1 secondo in base agli EXIF. I file ZWO da 3 secondi sono dark-flat. Ogni confronto usa nove ritagli da 128×128 pixel. La maschera per pixel anomali è stimata dalle altre pose del gruppo, escluse le due pose misurate.

Il rapporto confronta varianza delle somme in aperture disgiunte integralmente valide con la varianza attesa dai singoli pixel sullo stesso supporto. Si misura sui quattro piani di parità e sul mosaico intero, con le differenze centrate per parità e senza debayer né ricampionamento. Nella misura sui piani di parità, un passo corrisponde a due pixel del sensore. Il controllo permuta gli stessi pixel.

| Gruppo | Coppie | 1×8 orizzontale, mosaico | 8×1 verticale, mosaico | 8×8, mosaico | 8×8, mosaico permutato |
| --- | ---: | ---: | ---: | ---: | ---: |
| M8–M20 ZWO, dark 180 s | 7 | 1,0220 | 1,0204 | 1,0518 | 0,9796 |
| M8–M20 ZWO, dark-flat 3 s | 7 | 1,0212 | 0,9964 | 1,0453 | 0,9890 |
| IC 1805 Canon, pose scure 1 s | 5 | 1,1433 | 1,0095 | 1,0819 | 0,9866 |
| IC 1805 Canon, dark 60 s | 8 | 1,1272 | 1,0193 | 1,0945 | 0,9911 |

Le statistiche sono mediane sui ritagli delle coppie, non intervalli di confidenza. Sui singoli piani di parità Canon il rapporto orizzontale 1×8 è compreso fra 1,213 e 1,250 tra gruppi e colori. Nei campioni ZTF grezzi studiati in precedenza, il rapporto orizzontale era sotto l'unità. I risultati mostrano che la direzione e l'entità dell'effetto variano tra questi archivi e regimi. Tempi di esposizione, sensori e formato di acquisizione cambiano insieme. Il banco non isola il meccanismo elettronico, la risposta sotto illuminazione controllata o il comportamento nativo.

Riproduzione con Python 3.12. Passare a `covarianza-calibratori.py` la radice con i due pacchetti di dati congelati, il runtime scientifico, la directory delle DLL e un nuovo percorso JSON. Due esecuzioni hanno prodotto lo stesso SHA-256 del JSON decompresso 4f7852305babaae0cec73635767c09a449c20170b65891bea0d95dc183d8577d. PixInsight è rimasto chiuso.
