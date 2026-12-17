# BKL-046 — Coefficienti XNML spaziali e ImageIntegration

La rilettura indipendente degli archivi PixInsight build 1706 ha verificato lo SHA-256 di 116 artefatti, letto 40 XISF e decodificato 16 modelli XNML con 32.768 coefficienti Float32. Gli input di multiscale e PSF coincidono per campione. Gli otto output ImageIntegration coincidono bit per bit con gli export delle ricevute.

| Metodo | Griglie modificate attivando localScaleCorrections | Massima differenza nell'integrazione |
| --- | ---: | ---: |
| Multiscale | 0 su 8 | 0 |
| PSFSignal | 5 su 8 | 3,518e-3 |

Con PSFSignal e correzione locale attiva, la griglia delle scale del caso combinato contiene 1.022 valori distinti su 1.024 celle. Nella stessa serie, l'RMSE rispetto al riferimento è sceso da 5,651e-4 a 5,094e-4. Nei quattro confronti tra integrazione via XNML e integrazione delle immagini già normalizzate, la differenza massima osservata è pari a 2,236e-8 per campione.

La prova riusa un solo campo sintetico senza rumore. Il confronto verifica coefficienti, campioni e comportamento del consumatore in quel campo. L'interpolazione interna, i dati reali, il rumore indipendente e il dominio operativo restano da qualificare.

Il verificatore usa Python e la libreria standard. Richiede come argomenti la directory degli archivi storici, il [verificatore affine v648](../bkl046-ln-consumatore-v648/verifica.py) e il percorso di un nuovo JSON.

[Riscontro](riscontro.json) · [Verificatore](verifica.py)
