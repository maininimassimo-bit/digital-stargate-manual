# BKL-046 · ZTF M20, convoluzione incrociata con i modelli PSF locali

Per 28 coppie congelate ciascuna visita è stata convoluta con il modello stellare locale dell'altra, sulla griglia nativa. I kernel usano pesi positivi entro 3″ o 5″. Per stimare il fondo rimangono i punti che superano la soglia di massa valida in entrambe le immagini e le soglie originali di numerosità e copertura. La misura di riferimento usa gli stessi punti. [Protocollo](protocollo.json) · [Modelli e verifica su stelle escluse](../bkl046-ztf-m20-local-psf-holdout-20261208/README.md)

| Raggio | Massa valida per punto | Coppie lunari ammissibili | Controlli ammissibili | Massima variazione assoluta di coppia (DN) |
| --- | ---: | ---: | ---: | ---: |
| 3″ | 90% | 15 / 21 | 5 / 7 | 1,54 |
| 3″ | 95% | 13 / 21 | 4 / 7 | 1,32 |
| 3″ | 99% | 9 / 21 | 3 / 7 | 1,49 |
| 5″ | 90% | 13 / 21 | 4 / 7 | 1,34 |
| 5″ | 95% | 11 / 21 | 3 / 7 | 1,63 |
| 5″ | 99% | 1 / 21 | 0 / 7 | 0,47 |

A 5″ e con soglia 95%, la mediana lunare sul supporto comune passa da +1.029,94 a +1.028,88 DN, e quella dei controlli da −29,28 a −29,36 DN. Il segno resta positivo in tutte le coppie lunari ammissibili in ciascuno scenario. Il risultato delimita l'effetto sul fondo dei kernel locali entro 5″. Restano aperti gli effetti delle ali più estese, della copertura esclusa e della convoluzione sulle statistiche di rumore. [Riscontro](riscontro.json)

Il kernel identità riproduce il campionatore originale e le 28 misure originali coincidono. Due esecuzioni hanno prodotto lo stesso file. Per riprodurre, passare al generatore questa directory, gli ingressi del piano completo, l'archivio estratto dei modelli locali, la directory del codice di convoluzione centrale, la directory del protocollo gaussiano, il campionatore locale 2019 e un nuovo percorso di uscita. Nessuna prova nativa o chiusura scientifica. [Piano e FITS](../bkl046-ztf-m20-complete-frozen-cohort-20261208/README.md) · [Convoluzione centrale](../bkl046-ztf-m20-empirical-cross-convolution-20261208/README.md)