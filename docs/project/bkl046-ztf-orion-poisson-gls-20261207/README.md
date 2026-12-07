# BKL-046 · Iniezioni di sorgenti e copertura previsiva su Orione ZTF

Due coppie, quattro notti, 581 posizioni di fondo. Per posizione e magnitudine sono state aggiunte 16 realizzazioni Poisson nei pixel originali. Il termine di varianza della sorgente usa il GAIN FITS e i coefficienti del fit, inclusa la trasformazione della pila GLS. Le due stime leggono le stesse realizzazioni. Il confronto sui fondi esistente e stato riprodotto esattamente; una seconda derivazione dei coefficienti ha verificato la risposta unitaria e l'incertezza di fondo.

Intervallo di copertura osservato delle bande nominali al 95%. Gli estremi descrivono coppie, griglie e pesi, che condividono esposizioni.

| Magnitudine | Fit | Solo fondo | Fondo e sorgente |
| --- | --- | --- | --- |
| 16,0 | Pixel originali | 69,38–86,10% | 95,21–96,02% |
| 16,0 | Pila GLS | 71,33–89,09% | 94,41–95,51% |
| 18,5 | Pixel originali | 90,21–94,58% | 93,60–95,57% |
| 18,5 | Pila GLS | 90,56–94,64% | 93,25–95,23% |
| 20,5 | Pixel originali | 92,94–95,36% | 93,58–95,55% |
| 20,5 | Pila GLS | 91,19–95,08% | 91,65–95,28% |

La prova usa flussi sintetici su fondo archivistico, profili identici per iniezione e fit, e varianza della sorgente calcolata al flusso effettivamente iniettato. Restano aperti la stima della varianza dal flusso sconosciuto, il disaccordo di PSF, la saturazione, la conferma in altri campi e la prova PixInsight.

Riproduzione dall'archivio H/K: impostare OPENBLAS_NUM_THREADS=1 ed eseguire python -I -S -B inietta.py fonti con Python 3.12 e il runtime NumPy/Astropy registrato nel programma sorgente. Due esecuzioni hanno dato gli stessi byte. SHA-256 del riscontro e77d2049d81a76755dca578fdf4f458eee46d2ce469e35e99114e7e419fde794.