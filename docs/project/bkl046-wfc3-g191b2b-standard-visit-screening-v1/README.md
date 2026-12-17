# BKL-046 · Censimento WFC3 delle visite di G191‑B2B con una associazione per banda

Ho esaminato le nove visite rimanenti del catalogo con una associazione in ciascuna banda F438W, F606W e F814W. Il rapporto precedente copriva altre due visite. Le dieci visite con associazioni ripetute per banda del programma 12707 restano una coorte distinta. STScI identifica 12707 come programma di calibrazione della sensibilità spaziale UVIS. [Piano HST ciclo 19](https://hst-docs.stsci.edu/wfc3ihb/appendix-e-reduction-and-calibration-of-wfc3-data/e-6-the-cycle-19-calibration-plan) · [Protocollo](protocollo.json)

Le 27 interrogazioni MAST producono 56 FLC pubblici distinti. Le tre associazioni della visita ibnx01 non presentano FLC CALWF3 pubblici. Con gli stessi controlli applicati a GD71, 40 pose sono respinte per distanza del picco, otto per DQ nel nucleo, cinque per supporto e due per EXPSTART fuori dall’intervallo MAST. La posa ibcd61icq in F814W su UVIS1 è l’unica valida a entrambi i raggi e non completa una tripletta. [Acquisizione](acquisizione.json) · [Riscontro](riscontro.json)

Sulle undici visite già controllate risultano 68 prodotti FLC e zero triplette valide. Il risultato vale per le visite esaminate e i criteri fissati. FILTER_COLOR/2 resta aperto. [Riconciliazione](riconciliazione.json)

Lo ZIP contiene richieste e risposte MAST, FITS, mappe PAM, protocollo e rapporti. Per il replay estrarre lo ZIP e passare a misura.py la directory estratta, la directory NumPy 2.3.5 e Astropy 7.2.0, un nuovo JSON di risultato e lo SHA-256 di acquisizione.json. Per il riepilogo eseguire riconcilia.py con la directory estratta e un nuovo percorso di output.

