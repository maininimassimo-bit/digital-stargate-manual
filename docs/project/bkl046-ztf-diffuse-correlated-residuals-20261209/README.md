# BKL-046 — Residui spaziali tra visite ZTF nel Cigno

Quattro esposizioni ZTF r da 30 s del luglio e agosto 2018, sullo stesso quadrante di sensore. Il protocollo verifica gli otto FITS scientifici e DQ tramite il manifest originale. Il chiarimento delle coordinate, congelato prima di calcolare gli esiti, usa la differenza di CRPIX tra catalogo a pieno quadrante e ritaglio. Un offset nella ricevuta di recupero può riferirsi a un ritaglio intermedio. I pixel condivisi sono definiti nelle coordinate del rivelatore, senza ricampionamento.

## Esito primario e sensibilità

Il criterio primario dell'80% di pixel DQ zero e finiti in comune lascia 123 celle sulle 128 richieste. L'esito primario resta **supporto insufficiente**. I quattro livelli esplorativi predefiniti dopo il rifiuto, dal 60% al 75%, forniscono rispettivamente 446, 359, 257 e 172 celle da 64 px. I conteggi per quadrante e i risultati per singolo settore sono nel riscontro JSON.

Da due coppie disgiunte di visite in DN originali si ricavano due mappe di differenza, dopo sottrazione di una superficie affine. Il residuo RMS varia da 4,57 a 6,93 DN. Il coefficiente di Pearson tra celle adiacenti varia da 0,14 a 0,61. Il banco riusa queste due mappe in un modello con due coefficienti iniettati da 16 DN e confronta la geometria osservata con 512 permutazioni per ciascuna mappa e livello di supporto. Le permutazioni conservano esattamente i valori marginali. Il fit esclude un quadrante intero alla volta da entrambi i livelli di illuminazione e verifica il contributo iniettato nel quadrante escluso.

- Passando da due livelli identici a fattori imposti di 0,95 e 1,05, il numero di condizionamento scende in tutti i 16 confronti. Gli errori assoluti dei singoli coefficienti scendono in 13/16 confronti per ciascun coefficiente.
- L'errore nel quadrante escluso scende in 6/16 confronti. Considerando entrambi i disegni, la geometria osservata supera il 95° percentile delle permutazioni in 11/32 casi per quell'errore e in 4/32 per ciascun coefficiente.
- Le soglie riusano celle sovrapposte e gli scarti dei quadranti riusano parti delle stesse visite. I conteggi sono descrittivi. Il residuo comprende differenze di cielo, sorgenti e calibrazione. Restano aperti la verifica indipendente su altri campi, la misura della covarianza strumentale e il collaudo nativo con flat e fondo controllati.

## Riproduzione

Eseguire `analizza.py` con Python 3.12, il percorso locale del runtime NumPy/Astropy e un percorso di uscita JSON ancora assente. Impostare `OPENBLAS_NUM_THREADS=1`. Il percorso della coorte è ancorato dal protocollo. Le due esecuzioni hanno prodotto byte identici, con SHA-256 `bc025a1aef07731c9122a834733da1a6b4e46bc60549dc73dc217e48fc28afad`. La prova è offline. Zero avvii di PixInsight e zero chiusure scientifiche.
