# BKL-046 · NGC 1850 · Esposizioni ripetute nei tre filtri WFC3

La ricerca delle ripetizioni ha riesaminato 3.365 righe WFC3/UVIS delle risposte MAST conservate in v666. Nel raggio adottato di 9 arcmin dal centro di NGC 1850 compaiono nove record. Tre sono gli originali del 2010. Cinque dei sei candidati rimanenti escludono tutte e tre le stelle nelle geometrie controllate. L'unico record che fornisce nuove misure sulle stesse sorgenti è l'associazione F656N GO-14174 del 2015. Le pose F502N e F673N di N103B escludono le tre stelle anche nel rettangolo del mosaico completo.

## Riscontro sui pixel

L'associazione ICZA01060 contiene tre esposizioni FLC da 900, 1.050 e 925 secondi. Il WCS completo colloca le tre stelle su UVIS2 in tutte le pose. Il criterio DQ=0 di v667 esclude tutte e nove le combinazioni stella–esposizione tra nucleo, apertura estesa e anello del fondo. La maschera non segnala saturazione 256 nelle aperture. Il JSON riporta separatamente i flag in ciascuna regione.

Per capire se il candidato merita una misura successiva è stato effettuato un controllo esplorativo a 3 pixel, mantenendo l'intera apertura pulita e una soglia di almeno il 75% di pixel puliti nell'anello. Per la stella più debole la misura è possibile in tutte e tre le pose, con rapporti grezzi rispetto al suo conteggio del 2010 di −3,39%, −4,17% e +0,15%. Per la seconda stella è possibile su una sola posa, con +1,34%. La più brillante resta esclusa. Le differenze grezze combinano epoca, posizione, calibrazione CTE del prodotto FLC e stima del fondo. Non isolano una perdita differenziale CTE e non sostituiscono i criteri di v667.

## Riproduzione

Script, JSON e impronte sono pubblicati insieme. Le risposte MAST v666, il catalogo v667, le associazioni e i FITS sono conservati su H. I DRC e i primi header sono stati letti con richieste parziali. Per il candidato singolo F656N GO-16359 sono stati verificati entrambi i chip con il FITS completo. Due esecuzioni su DSG-Shared hanno restituito il medesimo JSON. La copertura vale per le risposte d'archivio e il cono verificati. Non è stato trovato un controllo indipendente a tre filtri per le stesse stelle. Nessun criterio scientifico chiuso.

[Archivio HST MAST](https://archive.stsci.edu/missions-and-data/hst) · [Flag DQ WFC3/UVIS](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps) · [Misure d'origine v667](../bkl046-spcc-wfc3-conteggi-v667/)
