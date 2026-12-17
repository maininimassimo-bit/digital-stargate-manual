# BKL-046 · G191‑B2B nelle visite di calibrazione spaziale WFC3 12707

Il censimento copre tutte le dieci visite di G191‑B2B del programma UVIS Spatial Sensitivity presenti nel catalogo congelato. Per ogni visita sono state interrogate tutte le 15 associazioni, cinque per banda in F438W, F606W e F814W. I cinque blocchi di tre associazioni sono fissati tramite gli identificativi di catalogo. Una tripletta richiede un solo prodotto valido per banda, lo stesso chip e dither e la stessa soglia temporale del protocollo precedente. [Piano HST ciclo 19](https://hst-docs.stsci.edu/wfc3ihb/appendix-e-reduction-and-calibration-of-wfc3-data/e-6-the-cycle-19-calibration-plan) · [Protocollo](protocollo.json)

Tutte le 150 associazioni hanno risposto e indicano 300 FLT pubblici CALWF3 distinti. Nessuna indica un FLC pubblico CALWF3. I 50 blocchi restano quindi privi di tripletta FLC. Dai sei FLT del primo blocco di ibwh01 ho verificato il subarray UVIS1-FIX, binning 1×1 e PCTECORR=OMIT. Il controllo diagnostico di questi sei FLT respinge cinque pose per distanza del picco e una per supporto dell’apertura. Il campione FLT riguarda un solo blocco. [Modello CTE STScI](https://hst-docs.stsci.edu/wfc3dhb/chapter-6-wfc3-uvis-charge-transfer-efficiency-cte/6-4-the-pixel-based-model) · [Metadati FLT](metadati-flt.json)

La riconciliazione ricostruisce tutte le 21 visite di G191‑B2B nel catalogo congelato, con 2, 9 e 10 visite disgiunte e rispettivamente 12, 56 e 0 FLC acquisiti. Nessuna fornisce una tripletta FLC valida. Restano da ottenere dati indipendenti per l’asse FILTER_COLOR/2. [Riconciliazione](riconciliazione.json)

L’archivio contiene le risposte MAST complete, i sei FLT campionati, le mappe PAM e gli script. Il replay offline rigenera il riscontro, i metadati e la riconciliazione.

