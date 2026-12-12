# BKL-046 · Esecuzione nativa di una ricetta ESO MUSE dentro DSG-Shared

Debian 12 è stato avviato sotto QEMU 11.1.4 in DSG-Shared, con due CPU virtuali, 2 GiB di RAM e un disco differenziale. L'immagine base coincide con il SHA-512 del distributore. QEMU è installato nella copia locale portabile di MSYS2. Nessun avvio di PixInsight è stato richiesto. [Immagini Debian](https://cloudfront.debian.net/cdimage/cloud/bookworm/latest/) · [Distribuzione QEMU per Windows](https://www.qemu.org/download/) · [Pacchetto Debian MUSE](https://packages.debian.org/bookworm/science/cpl-plugin-muse)

EsoRex 3.13.6 ha caricato nativamente MUSE 2.8.7. Il primo tentativo si è fermato perché la recipe richiede il tag PIXTABLE_OBJECT. Con il tag dichiarato nel sorgente, la ricetta muse_scipost_make_cube ha elaborato la tabella di riferimento AIP cube_resampling_pixtable.fits usando drizzle con pixfrac 0,6. [Definizione della ricetta](https://sources.debian.org/data/main/c/cpl-plugin-muse/2.8.7%2Bdfsg-3/recipes/muse_scipost_make_cube.xml) · [Dati di prova AIP](https://data.aip.de/projects/musepipeline.html)

Il FITS prodotto è stato recuperato dalla console seriale. Il suo SHA-256 coincide con quello calcolato dall'ospite Debian. La rilettura FITS ha confermato 9 piani di 23 × 109 pixel, con 22.024 voxel a flusso finito e varianza finita non negativa. Prodotto, console e ingressi replicabili sono archiviati su H:. Il risultato qualifica l'esecuzione di una ricetta sulla fixture nel nuovo ambiente. Restano da confrontare tagli diversi con il runtime nativo, riprodurre le tabelle A826 e verificare la versione storica 1.6.1.

[Riscontro](riscontro.json) · [Script eseguito in Debian al secondo tentativo](retry/guest.sh)
