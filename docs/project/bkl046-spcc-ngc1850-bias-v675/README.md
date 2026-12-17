# BKL-046 · NGC 1850 · Livello elettronico RAW e riproduzione dei FLT

Sui tre originali del 2010 è stato ricostruito il segnale dei FLT senza CTE partendo dai RAW. Per oltre 1,03 milioni di pixel DQ=0 per posa, il 99º percentile dell'errore assoluto è **al massimo 1,53 × 10⁻⁶ e⁻**. La corrispondenza verifica il riferimento superbias, la sottrazione del livello di fallback, i ritagli di flat e dark e la scala fotometrica. Costituisce un controllo per la successiva prova con CTE sul subarray.

| Filtro | Pixel DQ=0 ammessi | P99 errore assoluto in e⁻ usando EXPTIME | P99 usando DARKTIME |
| --- | ---: | ---: | ---: |
| F656N | 1.034.752 | 0,000001523 | 0,02356 |
| F502N | 1.034.745 | 0,000001264 | 0,02599 |
| F673N | 1.034.745 | 0,000001235 | 0,02492 |

La configurazione del subarray seleziona la riga CCDTAB UVIS2, amplificatore C, offset 3, gain comandato 1,5. Il valore di fallback è **2503,30005 DN** e coincide con BIASLEVC dei FLT. Il gain effettivo è circa **1,56 e⁻/DN**. L'algoritmo sottrae RAW meno superbias meno fallback, sottrae il dark scalato con EXPTIME e converte con gain, PFLTFILE e PHTRATIO. Nel ramo alternativo DARKTIME peggiora sistematicamente la corrispondenza, confermando quale tempo è stato usato su questa visita.

Nei due bias a pieno formato scelti in v674 la mediana delle righe, nelle colonne 2074–2103 di overscan virtuale adiacenti al segmento C, è **2503,0 DN**. La differenza dal fallback è **−0,30 DN**, circa **−0,47 e⁻**. Le mediane sono diagnostiche. Un fit bidimensionale completo dell'overscan e gli effetti introdotti nelle colonne del RAW ibrido vanno misurati prima di interpretare un'uscita CTE come fotometria del 2010.

Due esecuzioni su DSG-Shared hanno restituito il medesimo JSON. Lo script controlla gli SHA-256 di tutti gli input e usa i FITS e i manifest v667, v670 e v674 conservati su H. Occorre collocare il CCDTAB pubblicato da CRDS accanto allo script e passare la radice delle evidenze, la cartella v675 e la cartella delle dipendenze Python. Nessuna correzione CTE eseguita e nessun criterio scientifico chiuso.

[Manuale UVIS](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps) · [Implementazione calwf3 della sottrazione dark](https://github.com/spacetelescope/hstcal/blob/733bd3e2ff44ecab9721f33b52e7157a1f1eeca7/pkg/wfc3/lib/wf32d/dodark.c) · [CCDTAB CRDS](https://hst-crds.stsci.edu/unchecked_get/references/hst/t291659mi_ccd.fits) · [Geometria v674](../bkl046-spcc-ngc1850-ibrido-cte-v674/)
