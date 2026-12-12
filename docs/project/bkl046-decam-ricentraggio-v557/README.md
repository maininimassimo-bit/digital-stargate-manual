# DECam S12 — effetto del ricentraggio sulla ripetibilità dei flussi

BKL-046, asse NOISE_FLUX/1. Il test replica integralmente il riferimento v556 e confronta le aperture forzate e ricentrate sulle stesse sorgenti. Il centro viene stimato separatamente nelle due pose tramite il primo momento del segnale positivo nel nucleo, dopo sottrazione della mediana dell’anello locale. Sono ammessi spostamenti fino a 2,5 pixel. Le partizioni spaziali restano quelle di v556 e ciascuna variante stima il proprio fattore di scala sulle sole sorgenti di riferimento.

Il campione di verifica è rimasto di 256 sorgenti. Nella calibrazione una sorgente di 2021A-0923 è esclusa dal confronto appaiato. Il P95 dello spostamento dei centri fra le sei pose va da 0,57 a 0,71 pixel.

| Programma | Variazione della dispersione normalizzata a raggio 8 | Variazione a raggio 12 |
| --- | ---: | ---: |
| 2020B-0253 | +0,9% | −2,1% |
| 2021A-0244 | −3,8% | −11,3% |
| 2021A-0923 | −7,5% | +2,8% |

Il ricentraggio lascia invariato il conteggio dei confronti entro il ±10% dalla dispersione unitaria, pari a 1/6. Dopo il ricentraggio il P95 della differenza assoluta logaritmica del rapporto fra flusso a raggio 8 e 12 resta compreso fra 0,0266 e 0,0302. È una misura del cambiamento del profilo d’apertura che può includere rumore e fondo, utile da confrontare con un modello PSF indipendente.

Il confronto riguarda la procedura di ricentraggio specificata, con incertezze diagnostiche diagonali condizionate ai centri stimati. Resta aperta la validazione della copertura per sorgenti con un modello esplicito di PSF e covarianza. Due esecuzioni hanno prodotto lo stesso JSON. SHA-256 di `riscontro.json` `a67fdfc20e95ff3a9e3362b361b0d2ea038f216ff5da87f674179ad839f87a1c`.
