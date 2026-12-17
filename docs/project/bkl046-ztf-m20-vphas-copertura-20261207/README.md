# BKL-046 · Copertura VPHAS+ del campo etichettato M20

La query ESO TAP ha restituito 45 immagini VPHAS+ entro il cono di 0,22° sul puntamento effettivo. Il controllo interseca tutti i poligoni CCD con i 25 campioni di ciascuna delle 1.576 celle ZTF congelate. Le 13 coppie NB_659/r con campioni sovrapposti sono state selezionate con un intervallo massimo di 115 minuti tra gli inizi delle esposizioni.

La coppia che copre più celle comprende ADP.2015-05-11T10:20:38.700 e ADP.2015-05-11T10:20:45.120, esposte a distanza di 10,58 minuti. I poligoni condividono almeno 20 campioni in 1.330 celle, con supporto in tutte le sei aperture. Nell'apertura centrale larga la coppia copre 568 celle su 686, nell'apertura periferica larga 391 su 457. L'unione delle coppie arriva rispettivamente a 681 e 452 celle. Questi numeri descrivono il supporto geometrico. La colonna coveredAndClean applica anche la maschera PS1 r già verificata, senza presumere che i campioni VPHAS+ siano puliti.

Due ritagli SODA centrali di 406×406 pixel hanno confermato una coppia FITS leggibile sullo stesso CCD OmegaCAM numero 95. Date, esposizioni, centroidi WCS e intestazioni si trovano in cutout.json. Il test copre il centro. Restano da verificare i pixel, i pesi e la calibrazione sull'intera area e vanno modellati il contributo di Hα in r e la risposta angolare. Nessuna chiusura scientifica.

I due replay della geometria e i due del ritaglio hanno dato riscontri identici. Le copie H/K conservano risultati completi TAP, DataLink, FITS e strumenti di verifica.

- [ESO TAP e interrogazioni per impronta](https://archive.eso.org/tap_obs/examples)
- [Distribuzione ESO VPHAS+](https://www.hq.eso.org/cms/eso-archive-news/New-release-of-images-and-source-lists-for-the-VST-Photometric-Halpha-Survey-of-the-Southern-Galactic-Plane-and-Bulge-VPHASplus.html)
