# BKL-046 | Prova pilota DECam sulla larghezza delle sorgenti

Nei dodici FITS SCI/DQ verificati, lo stesso criterio di selezione ha mantenuto 24 candidati su 92 in NGC 1291 e 26 su 67 in NGC 253, misurati in tutte e tre le esposizioni r da 90 s del rispettivo campo. Le larghezze mediane equivalenti gaussiane ricavate dai momenti sono 1,016, 1,280 e 1,074 arcsec per NGC 1291 e 0,948, 1,120 e 0,981 arcsec per NGC 253, in ordine di visita. Sono stati usati timbri con DQ=0 e scala locale WCS derivata in ogni visita. [NOIRLab](https://www.ctio.noirlab.edu/noao/sites/default/files/DECam/DECamUG_v2.0.5-ARW.pdf#page=28) · [Astropy WCS](https://docs.astropy.org/en/stable/api/astropy.wcs.WCS.html)

La replica ha prodotto lo stesso JSON byte per byte. Astropy ha segnalato tre parole chiave FITS non standard. Gli avvisi sono archiviati. La prova seleziona picchi candidati senza catalogo esterno e misura larghezze entro un raggio fisso. Non valuta fotometria, colore o chiusure scientifiche.

Windows ha annullato l'elevazione per l'ancora MARS. R4 non ha ricevuto richieste e PixInsight è rimasto chiuso.
