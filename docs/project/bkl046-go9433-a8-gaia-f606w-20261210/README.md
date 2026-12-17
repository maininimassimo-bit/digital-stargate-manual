# BKL-046 — Fotometria sintetica Gaia F606W per le sorgenti A8

Gaia DR3 GSPC restituisce un flusso ACS/WFC F606W per due delle tre controparti. Entrambe hanno flag 1 per la banda. Per la regione 1071 il catalogo interrogato non restituisce una riga F606W.

| Regione | Conteggio HST corretto / atteso da Gaia, raggio 5 pixel |
|---|---:|
| 1079 e 1152 | 0,909 |
| 284 | 0,985 |

Per 284 il rapporto è 0,980 a sette pixel e 0,974 a nove. La conversione usa PHOTFLAM dai FITS A8 e le frazioni di energia racchiusa ACS pubblicate. I file FLT A8 non riportano correzione CTE completata. L'incertezza condizionale combina gli errori riportati, mentre gli effetti della CTE, della correzione d'apertura locale, della contaminazione e delle epoche diverse rimangono separati. Le misure da H e K coincidono byte per byte.

Il confronto usa lo stesso filtro, senza conversioni tra sistemi di magnitudini. La differenza fra le due sorgenti è un risultato da preservare nella verifica del recupero delle scie. La linearità delle pose lunghe resta aperta.

Dati della missione Gaia ESA elaborati da DPAC. [Catalogo Gaia DR3 GSPC](https://gaia.aip.de/metadata/gaiadr3/synthetic_photometry_gspc/) · [Calibrazione fotometrica ACS, tabella 3](https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/acs/documentation/instrument-science-reports-isrs/_documents/isr2008.pdf#page=10)
