# BKL-046 · Termine di colore PS1 su stelle riservate in M20 e Orione

Il confronto usa 27 stelle M20 e 78 di Orione con colore PS1 g-r verificato. L'offset e l'eventuale pendenza sono valutati su stelle spazialmente separate dai calibratori. La variante con pendenza pubblicata legge CLRCOEFF e PCOLOR dalle intestazioni FITS delle 14 visite e stima soltanto l'offset sui calibratori. Riferimenti: [calibrazione ZTF, sezione 10.1.1](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_pipelines_deliverables.pdf#page=74) · [API PS1 MAST](https://catalogs.mast.stsci.edu/docs/panstarrs.html).

| Campo | PSF | Solo offset | Termine FITS e offset | Termine stimato e offset |
| --- | --- | ---: | ---: | ---: |
| M20 | Empirica | 0,094 | 0,052 | 0,050 |
| M20 | Gaussiana | 0,096 | 0,061 | 0,043 |
| Orione | Empirica | 0,033 | 0,029 | 0,033 |
| Orione | Gaussiana | 0,026 | 0,026 | 0,025 |

Valori in magnitudini, mediane delle mediane degli scarti assoluti verso PS1. A M20 il termine FITS migliora 37/40 verifiche per ciascuna PSF. A Orione migliora 10/16 verifiche empiriche e 12/16 gaussiane, con variazioni mediane piu piccole. Le partizioni riusano stelle e visite. I confronti riguardano il trasferimento verso il sistema PS1 su stelle isolate; accuratezza assoluta in banda ZTF e prove PixInsight restano aperte.

Per riprodurre, passare a colore.py il riscontro stellare M20 ampio, M20-PS1-DR2.csv, il riscontro stellare Orione, Orion-PS1-DR2.csv e coefficienti.json. Per ricostruire coefficienti.json, passare a leggi-header.py le directory ritagli di M20 e fonti di Orione dei precedenti archivi. Tutti gli ingressi della verifica sono fissati da SHA-256. Due esecuzioni hanno prodotto gli stessi byte.