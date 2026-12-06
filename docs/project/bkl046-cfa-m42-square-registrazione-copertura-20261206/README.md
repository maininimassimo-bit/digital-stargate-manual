# BKL-046 · Copertura della registrazione e fotometria Square su M42

La prova rilegge 16 RAW e sei dark verificati. Propaga quattro stime dei centri alle aperture Square sulla stessa griglia locale. Le stime sono i centroidi misurati, l'affine con tutte le 20 stelle di calibrazione e due affini con le dieci stelle a sinistra o a destra della mediana sulla X di riferimento. Le 24 stelle di verifica restano fuori dai fit. Ogni misura usa l'intersezione del supporto di tutte le otto configurazioni, a pixfrac 0,7 e 1,0.

| Banda | Stelle comparabili | Scarto massimo usando la metà a X più basse | Scarto massimo usando la metà a X più alte | Inversioni di segno nelle due metà |
| --- | ---: | ---: | ---: | ---: |
| R | 23 | 0,83 punti percentuali | 1,32 punti percentuali | 3 e 6 |
| G | 24 | 0,39 punti percentuali | 1,12 punti percentuali | 3 e 9 |
| B | 23 | 1,36 punti percentuali | 1,97 punti percentuali | 3 e 5 |

Gli scarti misurano il cambiamento del confronto fra i due pixfrac rispetto alla registrazione affine completa. Nessuno dei contrasti con metà campo supera il 5% in valore assoluto tra i casi comparabili. I cambi di segno si riferiscono a questi contrasti locali. Il massimo spostamento dei centri usato nelle prove raggiunge 1,715 pixel nativi.

Il calcolo trasla i centri e conserva la scala locale dell'apertura, l'anello di fondo e il peso per supporto. Rimangono da provare un ricampionamento completo e l'accuratezza rispetto a una fotometria assoluta indipendente. Il riscontro riguarda questa coorte di M42 e non chiude il criterio nativo.

La replica ha prodotto lo stesso SHA-256. Rispetto al confronto precedente a quattro configurazioni, la coorte comparabile e il numero di campioni di apertura per stella rimangono identici. Il confronto con i nuovi supporti differisce per una sola stella R, con scarti di 0,00223 punti percentuali con l'affine completo e 0,00117 con i centroidi.
