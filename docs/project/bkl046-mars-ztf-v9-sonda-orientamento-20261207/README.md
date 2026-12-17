# BKL-046 MARS/ZTF v9, sonda di orientamento

Gli archivi consultati non contengono una prova PixInsight 1719 con i due FITS esatti. Le mappe XISF storiche BKL-051 consultate provengono dalla build 1706 e i riscontri precedenti BKL-046 sono simulazioni.

La sonda candidata apre in lettura Orion e M20 e acquisisce le misure grezze di pixel e coordinate celesti per quattro trasformazioni e due convenzioni del centro del pixel. Il verificatore indipendente restituisce una sola soluzione per campo oppure respinge l'osservazione. L'adattatore ricontrolla i due FITS per impronta e richiede custodia R4 continua. La sonda chiude le sole viste aperte e non invoca SPFC o MGC.

Gli otto casi simulati utilizzano i pixel reali e WCSLIB sui FITS vincolati. Nel caso errato piu vicino il residuo massimo e circa 0,716 arcsec per entrambi i campi. La soglia di 0,05 arcsec appartiene al collaudo offline. Restano da attestare il runtime nativo, chiudere le revisioni e ottenere l'ammissione R4 per la sonda separata. Il risultato offline non certifica l'orientamento nativo.
