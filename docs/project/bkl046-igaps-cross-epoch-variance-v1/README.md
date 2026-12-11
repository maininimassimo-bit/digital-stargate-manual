# BKL-046 — Trasferimento della varianza IGAPS fra 2003 e 2013

L'indice indica pose r di circa 10 secondi nel 2003. Ho fissato quattro coppie puntamento e offset di quell'anno con criteri adatti alla durata e alla codifica di qualità storica, mantenendo separati i campi già misurati. I settori senza coppie nella prima selezione restano nel registro. La coorte definitiva e il protocollo sono stati salvati prima del calcolo sui pixel.

## Verifica a 7×7 sui campi del 2003

| Campo | Riquadri valutati | Riferimento 0834 del 2003 | Riferimento 0834 del 2013 | Stima diretta da quattro riquadri locali |
|---|---:|---:|---:|---:|
| 7192 | 50 | 21,3% | 70,5% | 16,0% |
| 0023 | 0 | — | — | — |
| 1636 | 38 | 52,3% | 61,1% | 13,4% |
| 2881 | 15 | 231,9% | 15,5% | 8,2% |

Sono errori mediani assoluti relativi. Il campo 0023 ha prodotto otto riquadri dopo i controlli sui pixel e zero nel campione comune richiesto dai budget. Nel 2881 sono rimasti 15 dei 23 riquadri. Il risultato non dimostra che il riferimento della stessa epoca sia sempre il migliore. L'errore della stima locale è il più basso in tutti i tre campi valutabili rispetto alle due stime trasferite prive di adattamento.

## Verifica inversa sui campi del 2013

Ho riusato i 1.948 riquadri e le selezioni di calibrazione già congelate, riproducendo gli errori del riferimento 2013 prima di sostituire il riferimento. Con 0834 del 2003 senza adattamento l'errore mediano va dal 16,1% al 667,3%. Nei quattro campi la stima locale resta fra il 15,3% e il 18,6%. La riscalatura da 1×1 e i risultati per ciascun campo sono disponibili nei JSON.

Le due epoche differiscono anche per durata delle pose. Il confronto non isola un effetto temporale. Si tratta di quattro campi del 2013 e tre del 2003 valutabili, con selezione senza maschera Gaia per questo confronto. La prova non chiude NOISE_FLUX/3. I 32 CCD del 2003 e le due mappe di confidenza sono conservati su H: e sul volume della VM ospitato su K:. Le date degli header coincidono con l'indice, mentre la differenza fra i rispettivi orari raggiunge 4,45 secondi. [Indice e immagini IGAPS](https://www.star.ucl.ac.uk/IGAPS/images/)