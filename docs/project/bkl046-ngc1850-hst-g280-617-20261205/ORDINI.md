# Ordini sovrapposti alle righe Balmer nel G280

L'estensione usa entrambe le configurazioni CCD1 e verifica la corrispondenza dei 24 gruppi di coefficienti. Propaga otto ordini dispersivi e 360 picchi della diretta F606W. Gli ordini sono selezionati dove la sensibilità supera l'1% del proprio massimo. La scansione con 1001 e 2001 campioni trova gli stessi candidati entro 3 pixel, con distanze concordi entro 0,1 pixel.

Nel centro di Hβ, l'ordine −1 della sorgente 617 passa a 0,195 px dall'ordine +1 di una sorgente vicina e a 0,710 px dall'ordine −2 di un'altra sorgente. Entrambe le tracce attraversano anche le finestre laterali. Il nucleo Hβ ha 9 pixel saturi su 15 (DQ 256). Le finestre blu e rossa ne hanno rispettivamente 12 e 6 su 15. Il nucleo Hα ha tutti i 15 pixel DQ=0 e due tracce estranee a meno di 2 px.

I picchi F606W servono a selezionare le sorgenti. L'intensità dei contaminanti alle loro lunghezze d'onda resta da misurare. Il modello non include l'ordine zero, sorgenti esterne alla diretta o più deboli del limite di selezione. L'esposizione resta esclusa dalle misure spettroscopiche indipendenti di Hβ e Hα.

Riproduzione con Python 3.12, Astropy 7.2, NumPy 2.3.5 e SciPy 1.16.3. Includere nella stessa cartella geometria.py e riscontro.json dalla verifica iniziale, i FITS e le configurazioni elencati in acquisizione.json e le sei curve aggiuntive identificate nel codice. Le curve p2–p4 e m2–m4 provengono dallo stesso commit pubblico delle curve di primo ordine.

- [Calibrazione G280 e ordini UVIS](https://hst-docs.stsci.edu/wfc3ihb/chapter-8-slitless-spectroscopy-with-wfc3/8-2-slitless-spectroscopy-with-the-uvis-g280-grism)
- [Sensibilità CCD1 con revisione fissata](https://github.com/npirzkal/GRISM_WFC3/tree/5b2801e88eb663d3b1f3528677b6392a0da1ab96/UVIS)
- [Flag DQ UVIS](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps)
