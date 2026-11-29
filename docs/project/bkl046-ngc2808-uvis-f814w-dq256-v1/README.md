# BKL-046 · Sensibilità della maschera UVIS F814W al bit 256

Il replay cambia solo `driz_sep_bits` da 0 a 256 nelle due pose lunghe GO-11665 visita 05. I FITS originali, le maschere brevi e i criteri fotometrici restano quelli del controllo. La procedura conserva tutti i 124 casi.

| Transizione del verdetto | Casi |
| --- | ---: |
| INSUFFICIENT_COMMON_SUPPORT → INSUFFICIENT_COMMON_SUPPORT | 52 |
| INSUFFICIENT_COMMON_SUPPORT → MEASURED | 10 |
| SHORT_CENTRE_NOT_VERIFIED → SHORT_CENTRE_NOT_VERIFIED | 16 |
| TRAIL_NOT_CONTAINED → TRAIL_NOT_CONTAINED | 46 |

Misure entro il 5% con il replay alternativo **10**. Sorgenti distinte entro il 5% **8**. Nel nucleo della sorgente mirata restano **0/8** rifiuti della maschera, di cui **0** nella traccia. Esito fotometrico del caso `MEASURED`.

| Maschera | Rifiutati controllo | Rifiutati variante | Solo controllo | Solo variante |
| --- | ---: | ---: | ---: | ---: |
| ib4605ghq_sci1_crmask.fits | 246467 | 241871 | 4600 | 4 |
| ib4605ghq_sci2_crmask.fits | 274287 | 272543 | 1748 | 4 |
| ib4605gnq_sci1_crmask.fits | 144021 | 139423 | 4601 | 3 |
| ib4605gnq_sci2_crmask.fits | 155564 | 153872 | 1695 | 3 |

Fra i 1.024 picchi selezionati senza usare le maschere, **1024** sono rimasti rifiutati, **0** sono tornati ammessi, **0** sono stati rifiutati per la prima volta e **0** sono rimasti ammessi. Il campione è una selezione di candidati transitori. La classificazione fisica dei picchi e la qualifica in altre campagne restano aperte.

Il caso mirato è esplorativo. Il risultato aggiunge zero chiusure scientifiche e zero esecuzioni native di PixInsight.
