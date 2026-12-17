# BKL-046 · Censimento fotometrico delle visite WFC3 di GD71

Ho esaminato le 22 visite rimanenti nel catalogo pubblico congelato per F438W, F606W e F814W. Le quattro visite già collaudate restano nel rapporto precedente. I due insiemi sono disgiunti e ricostruiscono tutte le 26 visite di GD71 nel catalogo. Ho interrogato 66 associazioni e separatamente il record F814W individuale iege05nbq, che MAST espone fuori dall’associazione della sua visita. [Calibrazione UVIS STScI](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/photometric-calibration/uvis-photometric-calibration.html) · [Protocollo](protocollo.json)

Ho acquisito 114 FLC nuovi. Nove associazioni non restituiscono un FLC pubblico CALWF3. Fra i 114 prodotti, 60 sono respinti per DQ nel nucleo, 43 per distanza del picco, sei per metadati di esposizione e uno per supporto insufficiente. Altri quattro presentano EXPSTART fuori dall’intervallo di catalogo e sono conservati come casi esclusi, con la stessa tolleranza temporale del protocollo di partenza. La seconda esecuzione produce gli stessi byte. [Ricevuta](acquisizione.json) · [Riscontro](riscontro.json)

Con i 24 FLC precedenti, il censimento copre 138 prodotti pubblici. Nessuna delle 26 visite fornisce una tripletta completa per le aperture di 5 e 10 pixel. Il risultato vale per questo catalogo congelato e per i criteri fissati. FILTER_COLOR/2 resta aperto. [Riconciliazione](riconciliazione.json)

L’archivio contiene richieste e risposte MAST, FITS, mappe PAM, protocollo e rapporti. Per il replay estrarre lo ZIP e passare a misura.py la directory estratta, la directory NumPy 2.3.5 e Astropy 7.2.0, il nuovo percorso di risultato e lo SHA-256 di acquisizione.json. Per rigenerare il riepilogo eseguire riconcilia.py con la directory estratta e un nuovo percorso di output.

