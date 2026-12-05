# BKL-046 · Omega Centauri, verifica astrometrica con Gaia FPR

Il file originale ESA contiene 526.587 righe. Nell'area di raggio 0,065 gradi usata per le pose UVIS, 204.814 sorgenti fra G 18,5 e 21,5 hanno entrambe le componenti del moto proprio. Il file sorgente coincide con il checksum ESA ed è conservato integralmente, insieme al sottoinsieme riproducibile. Nel file manca RUWE. [Rilascio ESA](https://gea.esac.esa.int/archive/documentation/FPR/Introduction/sec_omega_cen/)

La prima versione ammetteva solo il codice 31 e ha respinto tutte le ancore. La seconda ammette anche il 95, che aggiunge lo pseudocolore a posizione, parallasse e moto proprio. Nessuna modifica ai limiti di magnitudine, alle soglie di qualità dichiarate, alla funzione di centroide, ai minimi di addestramento e controllo o al limite P90 di 0,75 pixel. I moti propri sono propagati dall'epoca del catalogo alla singola esposizione. [Modello dati ESA](https://gea.esac.esa.int/archive/documentation/FPR/chap_datamodel/sec_dm_focused_product_release/ssec_dm_crowded_field_source.html)

| Esposizione | Chip | Candidati nel chip | Addestramento | Controllo | P90 in pixel | Esito |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| ibla01eiq | 1 | 2172 | 907 | 893 | 0.356 | PASS |
| ibla01eiq | 2 | 2254 | 962 | 924 | 0.333 | PASS |
| idva07oqq | 1 | 7903 | 2534 | 2484 | 0.403 | PASS |
| idva07oqq | 2 | 7922 | 2397 | 2411 | 0.373 | PASS |
| idva07osq | 1 | 4446 | 1517 | 1503 | 0.413 | PASS |
| idva07osq | 2 | 4410 | 1470 | 1446 | 0.381 | PASS |
| idva07owq | 1 | 4445 | 1486 | 1493 | 0.476 | PASS |
| idva07owq | 2 | 4402 | 1435 | 1422 | 0.366 | PASS |

Superati **8/8** chip-esposizione. La fotometria con DQ d'archivio ha esaminato **892** casi di saturazione al nucleo, ha prodotto **3** misure con riferimenti brevi concordanti e ha trovato una misura entro il 5% fra posa lunga e riferimenti brevi. La sorgente Gaia DR3 6083702088238634880 sulla posa idva07osq ha uno scarto assoluto massimo del 0.90%. I risultati includono tutti gli scarti, fra cui 602 tracce oltre il perimetro e 153 aperture con una seconda componente satura.

Questa è la baseline con le maschere d'archivio. La riproduzione dell'effetto del bit 256 su una campagna indipendente richiede ancora il confronto fra i due replay delle pose lunghe. PixInsight è rimasto chiuso.
