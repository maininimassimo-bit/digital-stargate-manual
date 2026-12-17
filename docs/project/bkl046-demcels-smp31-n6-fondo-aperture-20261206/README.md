# BKL-046 · Sensibilità all’anello di fondo dei controlli SMP31 sul CCD N6

Il calcolo ripete il confronto delle pose DeMCELS 810113 (800 s) e 810107 (30 s) con la PSF gaussiana comune da 1,183″. Riproduce esattamente il riepilogo del fondo di riferimento a 5–7″. Confronta poi tre anelli di fondo mantenendo i medesimi centroidi, convoluzione e supporto fotometrico. Per ogni raggio e ogni anello la scala viene ricalcolata sulle stesse stelle di calibrazione disponibili per tutte le varianti. Ogni anello richiede almeno 400 pixel validi e copertura del 90%.

| Campione | Apertura | Sorgenti comuni | Fondo 4–5,5″ | Fondo 5–7″ | Fondo 6–8″ |
| --- | ---: | ---: | ---: | ---: | ---: |
| Luminoso | 2,5″ | 23 | −0,74% | −3,79% | −2,76% |
| Con filtro Gaia | 2,5″ | 9 | −1,17% | −4,31% | −3,06% |
| Luminoso | 3,5″ | 21 | −1,90% | −5,96% | −5,76% |
| Con filtro Gaia | 3,5″ | 9 | −2,20% | −6,12% | −6,40% |

Le cifre sono mediane degli scarti in flusso. Passando dall’anello 5–7″ a 4–5,5″, il cambiamento mediano per sorgente è +3,10 punti percentuali a 2,5″ e +3,75 a 3,5″ nel campione luminoso. A 2,5″ con l’anello interno lo scarto è negativo per 14 sorgenti su 23, a fronte di 23 su 23 con gli altri due anelli. Le tre varianti riusano la stessa coppia di pose. Un anello più interno può includere una quantità diversa di luce stellare o struttura diffusa. Il confronto quantifica la sensibilità alla procedura di fondo, lasciando aperta la scelta di un fondo fisicamente valido e la linearità del rivelatore.

Le due esecuzioni hanno prodotto lo stesso SHA-256, `1c76562e9a1df1a699fcd526368cdf4766d4b0b750c07dc1b9d3bcc6f27f5eb3`.
