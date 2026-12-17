# BKL-046 — Correzioni dei rapporti WFC3 su NGC 1850

La prova v669 rilegge i tre FLT della stessa visita e conserva le tre sorgenti dei confronti v667–v668. Tutti gli header hanno FLUXCORR=COMPLETE. I conteggi salvati sono già riportati alla scala UVIS1 da calwf3. Per confrontarli con la risposta UVIS2, il verificatore annulla la trasformazione dividendo per PHTRATIO. Applica anche la mappa d'area nella finestra effettiva del chip 2, le frazioni standard di energia racchiusa a 0,12 e 0,20 secondi d'arco e il fattore scalare da MJD 55008 alle date delle tre pose. Interpolando la stessa IMPHTTAB registrata dagli header si riproducono PHTFLAM1, PHTFLAM2 e PHTRATIO entro la tolleranza relativa verificata di 2 × 10⁻⁶. [Calibrazione UVIS calwf3](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps) · [Mappa d'area STScI](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/pixel-area-maps) · [Energia racchiusa UVIS](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/photometric-calibration/uvis-encircled-energy)

| ID Gaia, ultime cifre | F502N / F656N, 3 px | F673N / F656N, 3 px | F502N / F656N, 5 px | F673N / F656N, 5 px |
| --- | ---: | ---: | ---: | ---: |
| 8077952 | +5,29% | +6,51% | +6,22% | +7,00% |
| 7871488 | +17,39% | +11,94% | +17,54% | +5,91% |
| 9345152, riferimento più luminoso | −0,32% | +0,47% | +0,10% | +0,23% |

La tabella esprime lo scarto fra rapporti misurati corretti e rapporti previsti. Le correzioni comuni per filtro si elidono quasi interamente nel doppio rapporto, che conserva per le due sorgenti più deboli scarti fra +5,63% e +17,77% a 3 pixel. La calibrazione d'epoca è un fattore integrato per filtro, mentre l'energia racchiusa è una tabella standard a raggi nominali. Le tre immagini conservano PCTECORR=OMIT. Restano da quantificare la CTE, il contributo di contaminanti e la PSF locale. Le misure sono limitate a una visita e una sola posa per filtro e non validano una scala indipendente.

Il verificatore riproduce prima i tassi senza correzioni di v667 e conserva gli scarti dopo ciascun passaggio. Due esecuzioni hanno restituito lo stesso JSON. La IMPHTTAB, la mappa d'area e la tabella delle aperture sono custodite su H:. [Riferimento CRDS usato dalle immagini](https://hst-crds.stsci.edu/unchecked_get/references/hst/51c1638pi_imp.fits)