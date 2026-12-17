# BKL-046 · Riscontro periferico SkyMapper e DECam

Ho confrontato le [tessere periferiche archiviate](BKL-046-MARS-DECAM-SKYMAPPER-CAMPO-v1.md) con quattro pose DECam per campo sullo stesso reticolo celeste. Ogni interpolazione richiede quattro campioni validi in tutte le pose. Il confronto esclude le posizioni entro 6 arcsec da una sorgente Gaia in una qualunque delle sei epoche e usa mediane su una griglia 4 × 4 della tessera. Ogni sottotessera richiede almeno 40 posizioni. Le due esecuzioni hanno prodotto gli stessi byte.

| Campo | Punti comuni dopo Gaia | Sottotessere | Spearman tra strumenti | Dopo stima del piano con un quadrante escluso |
| --- | ---: | ---: | ---: | ---: |
| Orion | 990 | 9 | +0,167 a +0,383 | +0,667 a +0,750 |
| M20 | 1.607 | 16 | +0,021 a +0,268 | −0,441 a −0,300 |

Il risultato locale differisce da quello [sul ritaglio centrale](BKL-046-MARS-DECAM-SKYMAPPER-VALIDAZIONE-SPAZIALE-v1.md) in entrambi i campi. Le sottotessere periferiche sono più grandi di quelle centrali. Rimane quindi da separare l'effetto della regione dall'effetto della scala. I ranghi descrivono il supporto conservato e non convalidano la risposta assoluta, il fondo diffuso o la PSF. Nessuna chiusura scientifica.

- SHA-256 archivio H di `BKL046-MARS-DECam-SkyMapper-periferia-v1.zip` `9b311ee9d8595c9cb82dc64765269f843b31e8a5f82dedd0f6ffb64d3edde47d`
- SHA-256 riscontro `a7e6042d2bfc1ae971bceb9cf214f869affeaa8fed6a758a8eac015fc56e1fbd`
