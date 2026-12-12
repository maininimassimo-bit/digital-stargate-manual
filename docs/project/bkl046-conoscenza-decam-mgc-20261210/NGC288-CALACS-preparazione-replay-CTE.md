# Preparazione del replay CTE delle pose lunghe di NGC 288

Per otto esposizioni ACS/WFC da 130 s in F606W del programma HST 10775 sono stati verificati gli SHA-256 dei RAW originali, dei relativi FLT e FLC MAST e dei 18 file nel pacchetto di riferimenti CRDS. Gli header dei tre prodotti di ciascuna esposizione concordano per identità, intervallo di acquisizione, rivelatore, filtri e contesto CRDS. Il RAW e il FLT riportano `PCTECORR=PERFORM`, il FLC riporta `PCTECORR=COMPLETE`.

| Visita | Esposizioni | Contesto CRDS | BIASFILE | DARKFILE | DRKCFILE |
|---|---|---|---|---|---|
| `j9l9ab010` | `j9l9abyqq`, `j9l9abysq`, `j9l9abyuq`, `j9l9abywq` | `hst_1328.pmap` | `6631822mj_bia.fits` | `78f1841nj_drk.fits` | `78g02298j_dkc.fits` |
| `j9l9ad010` | `j9l9adabq`, `j9l9adadq`, `j9l9adafq`, `j9l9adahq` | `hst_1337.pmap` | `6631824oj_bia.fits` | `78f18363j_drk.fits` | `78g0244oj_dkc.fits` |

Il piano di ciascuna esposizione conserva i riferimenti registrati nei relativi header e l’impronta dello script esatto. I replay sono definiti con `PCTECORR=PERFORM` dal RAW originale, senza modifiche alle sue keyword. Le prime evidenze di confronto richiederanno i prodotti FLT e FLC del replay, la verifica delle uscite CALACS e il confronto con MAST sui piani SCI, ERR e DQ e sulle sorgenti Gaia già fissate per la stessa esposizione.

Il pacchetto interno `BKL046-CALACS-130s-Preparazione-Coorte-20261211.zip` è stato verificato su due volumi fisici. Gli hash completi sono nel [riscontro della preparazione](NGC288-CALACS-preparazione-replay-CTE.json).

Stato scientifico al momento di questo riscontro preparatorio. Zero replay da 130 s confrontati e zero requisiti scientifici chiusi.

## Esito del primo replay da 130 s

Il replay CALACS 10.4.1 dell’esposizione `j9l9abyqq` ha completato la correzione CTE di C e D. Ha raggiunto il limite di 12.000 secondi durante la correzione di A. CALACS e la procedura ospite hanno riportato il codice 124. QEMU è uscito con codice 0.

Il volume dei risultati contiene i log e i codici di uscita. I prodotti FITS finali sono assenti, quindi il confronto SCI, ERR, DQ e fotometrico con MAST resta aperto. Il tentativo e le relative impronte sono conservati su H: e K:. [Riscontro del timeout](NGC288-CALACS-replay-130s-timeout.json)
