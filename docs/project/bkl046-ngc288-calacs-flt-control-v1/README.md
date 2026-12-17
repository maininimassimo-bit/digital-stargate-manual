# BKL-046 — Confronto FLT CALACS senza correzione CTE sulle pose brevi NGC288

CALACS 10.4.1 è stato eseguito offline su DSG-Shared per j9l9abyoq e j9l9ada9q. In ciascun RAW di lavoro è stata modificata soltanto la scheda PCTECORR da PERFORM a OMIT. Il manifest registra l'impronta dell'originale, quella della copia e l'offset della modifica. Il guest verifica le impronte dei riferimenti storici, delle copie RAW e dei pacchetti. Entrambe le esecuzioni hanno restituito codice 0 e prodotto un FLT. L'esecuzione non comprende AstroDrizzle.

Nei FLT ricalibrati il valore DQ è zero in tutte le 24 posizioni fissate. I FLT e i FLC d'archivio riportano 4096 nelle stesse posizioni, confrontate per esposizione, chip e coordinate. Nei quattro chip ricalibrati non c'è alcun pixel con bit 4096. Nei corrispondenti FLT MAST i conteggi sono 30.853, 22.907, 28.903 e 23.627.

L'esito convalida il confronto per la configurazione FLT senza correzione CTE. Le uscite FLC ricalibrate, la riproduzione della maschera DrizzlePac e la qualificazione fotometrica richiedono evidenze distinte. Le due esecuzioni complete della prima posa hanno raggiunto il limite di tempo e il batch della seconda posa prosegue separatamente.

- [STScI — ricalibrazione manuale ACS](https://hst-docs.stsci.edu/acsdhb/chapter-3-acs-calibration-pipeline/3-5-manual-recalibration-of-acs-data)
- [Traccia MAST delle fasi DrizzlePac](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/6cb890e517f365eed0b0d1e26ce360d3f7b79071)
