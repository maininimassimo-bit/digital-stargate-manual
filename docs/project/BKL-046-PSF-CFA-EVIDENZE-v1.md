# BKL-046 · Incertezza PSF F606W e pesatura CFA

## Ali della PSF

Il confronto conserva la stessa apertura nelle ali per entrambi i modelli, ricalcola ampiezza e scelta nella griglia sotto perturbazione e misura separatamente il residuo L2 per pixel e l'errore integrato. Il confronto include 512 perturbazioni appaiate e cinque stime del fondo. La PSF a fuoco variabile riduce L2 e aumenta l'errore integrato in almeno 487 simulazioni simultaneamente per tutti i fondi in 11/16 sorgenti di 47 Tuc e 4/6 della Grande Nube di Magellano. Il risultato si ripete sulle stesse sorgenti con la correlazione AR(1) stimata nell'anello del fondo. Con correlazione di 0,5 su entrambi gli assi, sopra i valori osservati, resta in 10/22 sorgenti. Le correlazioni a due pixel mostrano deviazioni rispetto alla previsione AR(1).

Nelle decisioni mantenere esplicita la metrica fisica richiesta. Una scelta basata soltanto su L2 può peggiorare il flusso. Conservare maschera, centratura, fondo e condizioni di rumore insieme al risultato. La stabilità nelle simulazioni è condizionata alla coorte e ai parametri congelati. Restano aperti la covarianza completa, l'incertezza della centratura, le visite indipendenti e il confronto nativo fra filtri.

## Copertura Bayer in IC 1805

Con gli spostamenti misurati sui RAW, 72/72 stelle raggiungono almeno due contributi effettivi in tutte le celle di entrambe le metà con deposito da 1 pixel. A 0,70 pixel raggiungono la soglia 63/72. Con la maschera ricavata dai dark i conteggi sono 72/72 e 61/72. Con maschera e peso inverso alla dispersione dark diventano 63/72 e 42/72. Nessuna cella rimane priva di contributi. Si ripetono 179 delle 441 esclusioni nei dark separati.

Prima di interpretare la qualità di una ricostruzione verificare separatamente il numero di contributi positivi, il numero effettivo e il peso dominante. Una maschera stimata su pochi dark richiede verifica su immagini separate. I pesi analizzati escludono rumore fotonico, incertezza dei flat e comportamento nativo. Il confronto riguarda il caso IC 1805 e la calibrazione documentata.

## Riproduzione

Il [file di conoscenza](BKL-046-CONOSCENZA-PSF-CFA-v1.json) contiene il collegamento ai quattro criteri, le impronte dei rapporti integrali e i riepiloghi. Le directory di riproduzione contengono i sorgenti e i protocolli esatti usati, con riepiloghi e istruzioni per i quattro controlli. I dati RAW e i fascicoli integrali sono dipendenze esterne identificate per impronta. Queste prove sono offline. Restano aperti PSF_PIXEL/3, FILTER_COLOR/3, CFA_DITHER_DRIZZLE/3 e NOISE_FLUX/2.
