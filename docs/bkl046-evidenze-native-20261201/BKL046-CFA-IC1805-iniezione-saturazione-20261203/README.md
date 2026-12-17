# BKL-046 · Iniezione CFA con maschera di saturazione ricalcolata

Il replay da raw di IC 1805 riproduce il risultato di riferimento e aggiunge sul medesimo campione CFA un profilo gaussiano integrato sull’area del pixel. L’incremento in coordinate raw usa la risposta del flat della calibrazione A. I due rami confrontano i valori non troncati con la maschera originale e gli stessi valori con esclusione dei campioni che raggiungono 15.700 ADU. Registrazione, kernel, calibrazione A e apertura di raggio 8 pixel sono gli stessi.

| Picco del profilo | Casi con campioni nuovi esclusi | Bilineare | Deposito 1 px filtrato | Deposito 0,7 px filtrato |
| --- | ---: | ---: | ---: | ---: |
| 500 ADU | 0 / 128 | 99,98% | 99,95% | 99,92% |
| 30.000 ADU | 128 / 128 | 85,22% | 73,23% | 75,07% |

La tabella riporta il flusso recuperato mediano dopo il ricalcolo della maschera. In tutti i casi ad alto picco la copertura dell’apertura resta completa, pur perdendo 2.285 campioni di ingresso e pur diminuendo il flusso in tutti e tre i metodi. La riduzione mediana fra rami è di 15,47, 26,63 e 24,60 punti percentuali, rispettivamente. A picco basso i due rami coincidono. A maschera fissa, i campioni non troncati sono un riferimento controfattuale.

Questo test isola l’effetto dell’esclusione per soglia. Resta da verificare la risposta reale in saturazione, inclusi troncamento elettronico, diffusione lungo il sensore e perdita di linearità. Le pose e le stelle di verifica sono quelle di IC 1805 e i riscontri PixInsight restano separati.

Riproduzione con Python 3.12. Passare a verifica.py una cartella di uscita vuota, la radice O: dei rapporti congelati, i pacchetti Python e la directory delle DLL Visual C++ già presenti in PixInsight. PixInsight non viene avviato.
