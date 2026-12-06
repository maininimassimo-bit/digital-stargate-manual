# BKL-046 · SMP31 · Qualifica dei candidati indipendenti Mosaic II

Nella risposta SIA già archiviata compaiono tre pose da 300 s
Mosaic II del programma 2009B-0523, filtro Hα c6009, tutte dell'8
gennaio 2010. Sono indipendenti dalle pose DECam N662 per
strumento ed epoca. I FITS completi delle maschere sono stati
verificati contro gli MD5 dell'archivio. I ritagli degli HDU
scientifici e DQ hanno SHA-256 distinti e conservati.

Gli HDU suggeriti dalla ricerca non bastano a localizzare SMP31.
L'ispezione delle maschere complete individua il CCD corrispondente
in tutte e tre le esposizioni. Il calcolo ZPX usa i due segmenti
iniziali WAT ereditati dall'header primario e i segmenti successivi
del CCD, senza modificare i FITS. La WCS dell'immagine e della
maschera coincide nelle verifiche locali entro 5e-10 pixel.

| Fine posa UTC da SIA | CCD effettivo | Evidenza sul nucleo |
| --- | ---: | --- |
| 04:19:49,7 | 2 | Centro a circa 0,34 pixel dall'ultimo centro di pixel sulla colonna 2047. Apertura troncata. |
| 04:27:32 | 3 | Pixel centrale DQ4 e 37 pixel DQ4 entro 1,5″. |
| 04:35:14,3 | 2 | Pixel centrale DQ4 e 23 pixel DQ4 entro 1,5″. |

Per Mosaic II, il manuale NOAO documenta DQ4 come saturazione con
margine. Le due pose con copertura sufficiente non forniscono
quindi un nucleo interamente misurato e la terza resta esclusa per
bordo. Queste pose restano disponibili per confronti futuri delle
ali non mascherate con una verifica separata della risposta
spettrale e della PSF. Il filtro c6009 è distinto dal filtro N662.

Gli otto ritagli iniziali, le maschere complete, i ritagli degli
HDU corretti e i rapporti sono conservati su H:. Il replay dai
file archiviati coincide con il rapporto SHA-256
e58acfde236fc37d6250a454954c2e0940647f12466eb2a1e3c68b1f4bc15097.

- [NOIRLab Astro Data Archive](https://astroarchive.noirlab.edu/)
- [ZPX, convenzione FITS della NASA](https://fits.gsfc.nasa.gov/registry/zpxwcs.html)
- [Manuale NOAO, tabella DQ Mosaic 2-6](https://noirlab.edu/science/sites/default/files/media/archives/documents/scidoc1203.pdf#page=42)
- [Risposta del filtro c6009, SVO](https://svo2.cab.inta-csic.es/theory/fps/index.php?id=CTIO/MosaicII.Halpha)
