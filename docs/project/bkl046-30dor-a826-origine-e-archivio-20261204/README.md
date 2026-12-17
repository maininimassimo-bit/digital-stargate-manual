# BKL-046 · 30 Dor, avvisi di saturazione nei dati che compongono A826

La ricerca ESO ObsCore sul centro dei 25 punti seleziona tre cubi con copertura tra 655 e 659 nm. Sono A818, A785 e A826, tutti MUSE. La ricerca nel cerchio di circa 2″ restituisce otto prodotti. Per i tre cubi centrali, FITS e DataLink coincidono sui quattro ingressi grezzi di ciascuno, con insiemi disgiunti tra prodotti. [Ricerca e metadati ESO](https://support.eso.org/en-GB/kb/articles/archive-faq-getting-data-programmatic)

| Prodotto | Integrazione nominale totale | Grezzi con avviso di probabile saturazione nel log |
| --- | ---: | ---: |
| A818 | 40 s | 0/4 |
| A785 | 240 s | 0/4 |
| A826 | 2400 s | 3/4 |

I tre avvisi A826 riguardano tutti l'IFU 24 e indicano 48.709, 47.604 e 41.888 pixel su 17.909.760 per ciascuna esposizione. I tre log riportano anche avvisi sulla LSF e stime sostitutive usate in assenza di seeing valido. L'avviso di saturazione identifica un controllo da verificare sui grezzi. Per attribuirgli la depressione di A826 occorre ricostruire il contributo dei pixel dell'IFU 24 ai 25 spaxel e ai canali del profilo H-alfa. [Profilo e sensibilità alla PSF locale](../bkl046-30dor-muse-contrasto-psf-locale-20261204/README.md)

I CSV, i metadati DataLink e i log ESO sono archiviati su H con le rispettive impronte. I rapporti ricalcolati coincidono. Nessun avvio PixInsight e nessuna chiusura scientifica.
