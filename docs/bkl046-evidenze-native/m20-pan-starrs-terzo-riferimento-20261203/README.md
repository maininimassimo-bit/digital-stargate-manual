# BKL-046 · M20, terzo riferimento ottico nelle zone periferiche [0,1] e [1,1]

Le due zone sono state fissate prima di consultare Pan-STARRS1. Sono gli estremi osservati dell'accordo tra RAW DECam e SkyMapper nelle sei zone già misurate. L'inventario MAST restituisce 14 acquisizioni singole complete in comune fra centro e periferia. Sono stati richiesti gli stack e la prima acquisizione di ciascuna delle tre notti cronologicamente più antiche. Per tutte le immagini si usano le maschere FITS intere e il peso valido, con WCS e taglio Gaia. Il confronto a tre strumenti usa gli stessi punti e richiede almeno otto sottotessere appaiate.

Le tre notti singole conservano da una a sei sottotessere appaiate. La misura con supporto sufficiente usa gli stack. Il risultato rimane quindi un riscontro multi-epoca e resta da replicare con singole notti.

| Campo e zona appaiata | Sottotessere | Pan-STARRS1 / RAW DECam | Pan-STARRS1 / InstCal | Pan-STARRS1 / SkyMapper |
| --- | ---: | ---: | ---: | ---: |
| Centro abbinato a [0,1] | 10 | +0,800 | +0,818 | +0,800 |
| Periferia [0,1] | 10 | +0,006 | +0,188 | +0,255 |
| Centro abbinato a [1,1] | 11 | +0,850 | +0,864 | +0,850 |
| Periferia [1,1] | 11 | +0,345 | +0,227 | +0,464 |

I valori sono le mediane di Spearman tra le coppie per strumento, prima del controllo del fondo. Dopo la rimozione planare per colonne, il confronto periferico fra SkyMapper e Pan-STARRS1 è +0,576 in [0,1] e +0,482 in [1,1]. In [0,1] il confronto di Pan-STARRS1 con DECam resta debole, sia con RAW sia con InstCal. Lo stack conferma che il calo rispetto al centro è osservabile anche cambiando riferimento. I due estremi scelti non rappresentano una stima delle sei zone. Restano aperte la replica su esposizioni singole, la PSF e la causa fisica o strumentale. Nessuna prova nativa o chiusura scientifica.

I FITS originali sono conservati su H:. Su O: sono disponibili codice, manifest e misure. [Accesso Pan-STARRS1 MAST](https://outerspace.stsci.edu/spaces/PANSTARRS/pages/298812251/PS1%2BImage%2BCutout%2BService)

## Riproduzione

`inventaria.py` consulta il catalogo. `acquisisci.py` scarica tre epoche singole, gli stack disponibili e le mappe di validità. `verifica.py` ricostruisce i campioni dai ritagli e dalle maschere originali. `confronta.py` verifica il supporto comune con DECam e SkyMapper. Le verifiche usano Python 3.12 con Astropy 7.2.0 e NumPy 2.3.5.

