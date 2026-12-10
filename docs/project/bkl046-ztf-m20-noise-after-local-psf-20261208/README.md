# BKL-046 · ZTF M20, contrasto di rumore dopo convoluzione locale

Il confronto ricalcola le differenze di varianza a uno e due pixel sulle esposizioni originali e dopo convoluzione incrociata con i modelli stellari locali entro 5″. Usa gli stessi campioni prima e dopo, per le due esposizioni e le due scale. Le soglie originali di copertura restano attive. Il filtro identità riproduce il campionatore prima della convoluzione. [Protocollo](protocollo.json) · [Convoluzione sul fondo](../bkl046-ztf-m20-local-psf-cross-convolution-20261208/README.md)

Con soglia del 95% della massa valida a ogni angolo, passano 13 coppie lunari e quattro controlli.

| Gruppo | Contrasto robusto prima / dopo (DN²) | Contrasto dei secondi momenti prima / dopo (DN²) |
| --- | ---: | ---: |
| Luna alta | +62,07 / +3,00 | +34,71 / +4,20 |
| Controlli | −4,54 / −1,75 | −7,98 / −0,88 |

A soglia 90% passano 17 coppie lunari e sei controlli. Tutte le coppie lunari ammissibili conservano un contrasto positivo dopo la convoluzione con entrambi gli stimatori, a entrambe le soglie. I secondi momenti qui sono centrati e privi della correzione per covarianza tra visite. Il confronto quantifica l'effetto congiunto della convoluzione e delle correlazioni che introduce. Resta aperta l'attribuzione del residuo e l'effetto delle ali oltre 5″. [Riscontro](riscontro.json)

Due esecuzioni hanno prodotto JSON identici. Per riprodurre, passare al generatore questa directory, gli ingressi del piano completo, l'archivio estratto dei modelli locali, la directory del codice di convoluzione centrale, quella del codice di convoluzione locale, quella del protocollo gaussiano, quella della misura di rumore nativo, il campionatore locale 2019 e un nuovo percorso di uscita. Nessuna prova nativa o chiusura scientifica. [Piano e FITS](../bkl046-ztf-m20-complete-frozen-cohort-20261208/README.md)