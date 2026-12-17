# BKL-046 · Due misure delle ali PSF in F606W

L'errore dei pixel e quello del flusso integrato rispondono a domande diverse. Residui positivi e negativi possono compensarsi nella somma. Il confronto usa gli stessi pixel delle ali per entrambi i modelli e conserva entrambi gli errori anche quando portano a scelte diverse.

| Controllo | Campione | Esito |
|---|---|---|
| Scelta con stella e banda escluse | GD153 e GRW70, modelli già adattati su 44 esposizioni WFC3 | In F606W il modello a fuoco variabile riduce L2 del 42% e del 29%. L'errore integrato sale rispettivamente a 1,69 e 7,69 volte quello del circolare. |
| Terza stella | P330E, quattro pose di due visite con maschere DQ nel nucleo | Il modello a fuoco variabile riduce l'errore mediano sui pixel del 5–8% e aumenta quello sul flusso del 4–60% secondo il centro. Cambiare il fondo usando i quadranti, a modelli fissi, conserva il verso del confronto in entrambe le visite. |
| Nucleo integro e maschere trasferite | GD153, sei pose di quattro visite e quattro maschere P330E | A nucleo integro, L2 migliora in sei pose e il flusso peggiora in quattro. Con le maschere, L2 migliora in tutte le 24 combinazioni e il flusso peggiora in 20. Le combinazioni riusano pose e maschere. |
| Altro programma con nucleo integro | GRW70, programma 11426, cinque pose di cinque visite valutabili | SNR nelle ali da 0,05 a 2,76 con i soli ERR. L2 cambia meno dello 0,23% fra i modelli. Una sesta posa ha flusso netto non positivo. |

Per la decisione tecnica, una riduzione del residuo L2 accompagnata da aumento dell'errore integrato va registrata come esito discordante. Le prove con nucleo pulito, DQ naturale, maschere trasferite e varianti di fondo o centro conservano etichette separate. Per la prossima validazione servono un campione esterno con segnale nelle ali sufficiente secondo un criterio fissato prima della misura, l'incertezza propagata e una prova PixInsight ammessa. Restano aperti PSF_PIXEL/3 e FILTER_COLOR/3. [File di conoscenza e impronte](BKL-046-CONOSCENZA-PSF-F606W-v1.json)
