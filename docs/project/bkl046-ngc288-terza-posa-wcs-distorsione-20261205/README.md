# BKL-046 · NGC 288, WCS e distorsione nella terza posa breve

La posa FLC j9l929dwq contiene il modello SIP e le estensioni D2IMARR e WCSDVARR. Tre soluzioni WCS di archivio e la soluzione primaria senza le due tabelle sono state sottoposte alla stessa registrazione a cattura ampia. Si è mantenuta la soglia storica di 0,75 px e si sono escluse le 12 stelle fotometriche. Due esecuzioni dalla sorgente e dalla copia storica coincidono.

| Soluzione | p90 sul chip 2 | p90 sul chip 1 |
| --- | ---: | ---: |
| Primaria completa | 1,101 px | 1,105 px |
| Alternativa A completa | 1,101 px | 1,105 px |
| Alternativa B completa | 1,025 px | 1,248 px |
| Primaria SIP, senza tabelle | 1,102 px | 1,262 px |

L'alternativa B sposta la proiezione grezza di circa 23 pixel al p90 e rimane fuori soglia dopo la registrazione. Togliere le tabelle modifica le proiezioni di circa 0,04–0,10 px al p90 e peggiora sul chip 1. La posa resta da qualificare. La griglia empirica F606W SM3 ufficiale è stata riletta con la stessa impronta della copia già in archivio per il prossimo controllo sui centroidi.

- [STScI · Riferimenti geometrici ACS](https://hst-docs.stsci.edu/acsihb/chapter-10-imaging-reference-material/10-4-geometric-distortion-in-acs)
- [STScI · Griglie PSF ACS](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/psf)
