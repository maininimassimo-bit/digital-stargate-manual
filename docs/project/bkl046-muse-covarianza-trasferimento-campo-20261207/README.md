# BKL-046 · Trasferimento della covarianza MUSE fra due campi

La covarianza è stimata soltanto sul cubo 30 Doradus e applicata senza riadattamento a sei ritagli NGC 1850 appartenenti a tre prodotti ESO. Ogni previsione usa la finestra spettrale opposta. Sono stati valutati 142 casi apertura-finestra per ciascuna delle tre ampiezze. Altri 50 casi sono esclusi per copertura insufficiente e rimangono nel rapporto. I ritagli della stessa visita condividono il prodotto ESO.

| Apertura | Mediana errore assoluto STAT | Diagonale trasferita | Covarianza completa trasferita |
| --- | ---: | ---: | ---: |
| 1×1 | 11,5% | 8,1% | 8,1% |
| 3×3 | 19,9% | 12,1% | 34,0% |
| 5×5 | 25,1% | 18,4% | 66,0% |

Nessun modello raggiunge entrambe le soglie aggregate del protocollo. Nel 5×5 il 90º percentile della covarianza completa è 116,5%. Il miglioramento misurato all’interno di 30 Doradus per aperture estese non si trasferisce a NGC 1850. Le prove lasciano aperto NOISE_FLUX/3.

Eseguire `verifica.py` con runtime NumPy/Astropy, directory del protocollo e del verificatore 30 Doradus pubblicati in `3bf1fe80dac41adfaa5304b5e001f57b2415054e`, cubo 30 Doradus, directory dei ritagli NGC 1850, `protocollo.json` e nuovo rapporto. I FITS restano negli archivi locali. La grafia Angstrom viene confrontata senza distinzione di maiuscole, mantenendo la corrispondenza WCS fra DATA e STAT.