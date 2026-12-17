# BKL-046 · NGC 6888 F656N · confronto RAW, FLT e FLC

Confronto per chip della [coppia di riferimento](../bkl046-f656n-ngc6888-censimento-dq-20261205/README.md).
I quattro FITS RAW e FLT sono stati scaricati e riletti per hash.
Le due FLC provengono dal censimento precedente, con le stesse impronte.
Due esecuzioni hanno confrontato ogni pixel delle quattro coppie di
matrici DQ calibrate, 33.603.584 posizioni in totale. Il rapporto
ripetuto ha SHA-256
40e714e80d976d1c5ce29011657ddeef60c1834c6c37e1a673ddf4d9263302a3.

| Esposizione | UVIS | Bit 4096 in entrambe | Solo FLT | Solo FLC |
|---|---:|---:|---:|---:|
| ifiv01leq | 1 | 3.392.472 | 208.868 | 120.112 |
| ifiv01leq | 2 | 2.014.692 | 191.407 | 119.809 |
| ifiv02ifq | 1 | 113.574 | 30.013 | 6.576 |
| ifiv02ifq | 2 | 94.285 | 25.667 | 5.425 |

I RAW rappresentano DQ come immagine costante a zero. Il bit 4096 è
presente in entrambe le versioni calibrate. Per ifiv01leq la FLC marca
5.647.085 pixel, pari al 33,6% delle posizioni attive. I chip sono
stati identificati da SCI e i prodotti calibrati sono stati
confrontati sulla griglia intera del rivelatore, dopo confronto di
forma, binning e trasformazione lineare del rivelatore.

Le FLT e FLC riportano la stessa versione CALWF3, lo stesso MDRIZTAB
e la stessa associazione entro ciascuna esposizione. PCTECORR risulta
PERFORM nelle FLT e COMPLETE nelle FLC. Le differenze di maschera non
isolano l'effetto CTE perché il confronto non controlla le esecuzioni
AstroDrizzle. STScI definisce 4096 come flag di raggi cosmici assegnato
da AstroDrizzle e descrive aggiornamenti alle maschere FLT e FLC.
La correttezza dei singoli flag rimane da determinare con una
riesecuzione su copie degli ingressi e un controllo astrometrico
indipendente. Le soglie e le esclusioni del censimento restano valide.

- [Definizione ufficiale del bit UVIS](https://hst-docs.stsci.edu/wfc3dhb/chapter-2-wfc3-data-structure/2-2-wfc3-file-structure)
- [Uso di resetbits e aggiornamento della maschera](https://hst-docs.stsci.edu/drizzpac/chapter-6-reprocessing-with-the-drizzlepac-package/6-3-running-astrodrizzle)
