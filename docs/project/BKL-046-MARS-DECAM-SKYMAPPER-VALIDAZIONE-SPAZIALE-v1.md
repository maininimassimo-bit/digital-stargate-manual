# BKL-046 · Verifica spaziale del confronto SkyMapper e DECam

La [diagnostica precedente](BKL-046-MARS-DECAM-SKYMAPPER-CONFRONTO-v1.md) confrontava i residui dopo un piano stimato su tutte le tessere. Questa verifica rilegge le stesse mediane e usa i centri geometrici delle 16 tessere. Per ogni posa, stima un piano su 12 tessere e valuta le quattro escluse. Le partizioni escludono a turno una riga, una colonna o un quadrante. Due esecuzioni hanno prodotto gli stessi byte.

| Campo | Righe escluse | Colonne escluse | Quadranti esclusi |
| --- | ---: | ---: | ---: |
| Orion | +0,688 a +0,785 | +0,415 a +0,526 | −0,182 a +0,062 |
| M20 | +0,903 a +0,965 | +0,853 a +0,944 | +0,835 a +0,950 |

Le celle della tabella riportano il minimo e il massimo di Spearman tra le coppie di esposizioni dei due strumenti. I gradienti dei piani stimati sulle 16 tessere sono opposti in Orion, con coseni tra −0,968 e −0,917, e quasi paralleli in M20, con coseni superiori a +0,999. In Orion la concordanza dei residui dipende dalla partizione. In M20 rimane positiva in tutte le partizioni esaminate.

I risultati riguardano il solo ritaglio centrale. Le esposizioni condividono la stessa struttura celeste e i coefficienti non vanno interpretati come repliche indipendenti. Questo passaggio non attribuisce l'origine dei gradienti e non convalida il fondo su tutto il campo, la risposta di banda o la PSF. Nessuna chiusura scientifica.

- SHA-256 archivio H di `BKL046-MARS-DECam-SkyMapper-validazione-spaziale-v1.zip` `ce773f140d35ab492cdb1b88a5e6fbc9b1230e01d96e220a7459d7bff6fe9941`
- SHA-256 riscontro `4ef2bbba3793bbbbeac3c4d0bb4c2ff6cf67f135e9a6d67cea19a4bf0c0a5ad4`
