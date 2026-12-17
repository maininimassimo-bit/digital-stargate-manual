# BKL-046, sensibilità spaziale della stima del fondo sui flat RED TV4

Le misure sono state riprodotte dai 14 FITS TV4 e coincidono byte per byte con il riscontro fissato. L'analisi usa le due coppie di flat riservate, da 33,5 e 303,5 ms. Su ciascuna valuta quattro fasi e 16 selezioni spaziali dei nove riquadri. Sono state ricalcolate le metriche sulle aperture trattenute, mantenendo fisse le predizioni di fondo. Il riferimento usa gli altri otto riquadri.

| Variante | Quota oltre 1,96 sigma, differenza in punti percentuali | Errore mediano del fondo, differenza in DN |
| --- | ---: | ---: |
| Stessa riga | -0,553 a +0,335 | -4,321 a +3,047 |
| Stessa colonna | -0,112 a +0,707 | -0,315 a +1,916 |
| Senza correzione | -0,149 a +1,253 | -2,758 a +16,609 |

La stima per riga riduce la quota di superamenti in 90 dei 128 scenari, la aumenta in 33 e la lascia identica in cinque. Riduce l'errore mediano del fondo in 76 scenari e lo aumenta in 52. Nessuna variante domina il riferimento su entrambi gli indicatori. Le selezioni si sovrappongono e le fasi riutilizzano gli stessi frame. Questi intervalli descrivono la sensibilità sul campione. La verifica della copertura e della trasferibilità richiede acquisizioni indipendenti.

Con Python 3.10+ eseguire analizza.py con protocollo.json e il riscontro sorgente indicato nel protocollo. Il pacchetto di archivio include la replica delle misure dai FITS. Le prove native e i criteri di chiusura scientifica conservano i requisiti originari.

[Misure sorgente](../bkl046-tv4-red-directional-pedestal-20261208/riscontro.json)
