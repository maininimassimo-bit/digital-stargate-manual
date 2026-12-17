# BKL-046 — Esposizioni complete delle associazioni MAST NGC288

Le tabelle ASN j9l9ab010 e j9l9ad010 definiscono due visite con cinque esposizioni F606W ciascuna. Ogni visita ha una posa da 10 s e quattro da 130 s. Il manifest conserva le identità dei due ASN e dei dieci FLC, con URL MAST pubblici, dimensioni e impronte. Questi FLC includono la storia DQ dell'archivio e vanno mantenuti immutati durante qualsiasi riproduzione.

Per le 24 posizioni fissate nelle due pose brevi, il verificatore proietta il pixel della posa breve sulle quattro pose lunghe della stessa visita tramite le WCS dei FITS e cerca il massimo SCI entro un raggio di tre pixel. Delle 96 proiezioni attese, 95 hanno un solo chip utile. Quarantasette sono nella prima visita e 48 nella seconda. Tutte le 95 regioni contengono almeno un pixel con bit di saturazione 256 o 2048 e tutti i 95 massimi SCI selezionati presentano almeno uno dei due bit. In 89 regioni il massimo SCI è entro due pixel dalla proiezione. Le otto regioni che includono il bit 4096 sono già sature secondo la maschera indipendente 256/2048.

Con questo criterio le pose lunghe delle due visite non forniscono nuclei privi di saturazione per il campione. L'inventario definisce gli ingressi per un replay del DrizzlePac e il confronto suggerisce di valutare separatamente le pose brevi. La proiezione WCS costituisce un controllo locale. La causa del bit 4096 nei singoli pixel e l'accuratezza fotometrica richiedono prove dedicate.

- [STScI — DrizzlePac e rejection dei raggi cosmici](https://hst-docs.stsci.edu/drizzpac/chapter-6-reprocessing-with-the-drizzlepac-package/6-3-running-astrodrizzle)
