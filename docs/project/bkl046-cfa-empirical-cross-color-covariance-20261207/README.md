# BKL-046 · Covarianza empirica tra colori nelle aperture CFA

Il banco riproduce le aperture geometriche comuni a entrambi i metodi e a entrambi i canali per R−G e B−G. Le due quantità sono differenze lineari di flusso. Il calcolo riproduce i coefficienti del rapporto precedente e propaga le matrici empiriche delle pose scure sui pesi dei due canali. Il confronto isola il termine di covarianza tra colori mantenendo la covarianza interna a ciascun colore in entrambi i modelli. Lo shot noise della sorgente è modellato indipendente e il guadagno assume 0,25, 1 oppure 4 elettroni/ADU come in precedenza. L'errore quadratico medio include il bias del profilo simulato.

| Scala del profilo | R−G, intervallo delle mediane MSE debayer/CFA | Casi favorevoli al debayer | B−G, intervallo delle mediane | Casi favorevoli al debayer |
| --- | ---: | ---: | ---: | ---: |
| 4 ADU | 0,725–0,764 | 504/504 | 0,726–0,751 | 504/504 |
| 16 ADU | 0,726–0,781 | 504/504 | 0,726–0,764 | 504/504 |
| 64 ADU | 0,735–0,830 | 502/504 | 0,733–0,795 | 504/504 |
| 256 ADU | 0,816–1,985 | 307/504 | 0,739–1,099 | 401/504 |
| 1024 ADU | 0,988–6,093 | 104/504 | 0,753–3,567 | 225/504 |

La correlazione mediana con debayer anticipato varia da −0,037 a +0,050 per R−G e da +0,019 a +0,034 per B−G, tra geometrie e modelli di calibrazione. Sulla griglia provata, includere il termine tra colori cambia la preferenza in due casi B−G a 256 ADU. I 504 casi per scala riusano siti e calibratori. La misura riguarda l'errore delle differenze lineari di un profilo simulato e un mosaico sintetico. La fotometria in magnitudini, la risposta al colore dei sensori e il confronto nativo restano aperti.

Riproduzione con Python 3.12. Passare a `covarianza-colori.py` la radice dei banchi verificati, il runtime scientifico, le DLL del runtime, le directory dei FITS WFC3 e ZTF e un nuovo percorso JSON. Due esecuzioni hanno prodotto lo stesso SHA-256 b670d82c12046c0c318a8a5cdc0c0492ba0684eecac2b317bfb7811fa1bd2016. PixInsight è rimasto chiuso.
