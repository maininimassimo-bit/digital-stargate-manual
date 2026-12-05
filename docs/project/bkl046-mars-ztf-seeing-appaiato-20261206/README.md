# Seeing nominale e supporto comune nelle aperture ZTF

Il confronto rilegge i sedici FITS riscaricati da IRSA, le fonti stellari minime e i rapporti di ripetibilità vincolati. In questi FITS SEEING è dichiarato in pixel. La conversione usa la scala WCS di ogni immagine. Nella selezione delle notti, il campo omonimo del catalogo IRSA è espresso in arcosecondi. [Metadati del catalogo IRSA](https://irsa.ipac.caltech.edu/onlinehelp/ztf/ztf/results.html)

Si applica all'immagine più nitida un kernel gaussiano nominale troncato a quattro sigma. Il confronto usa gli stessi centroidi, stelle, aperture e maschere espanse prima e dopo il filtro. I pixel usati richiedono supporto valido sull'intera finestra del kernel. La scala di flusso è stimata in settori disgiunti da quelli di verifica. Il rapporto registra anche il secondo momento effettivo del kernel sul reticolo.

| Campo ed epoca | Stelle a supporto comune | Risultato |
| --- | ---: | --- |
| Orion 2018-09-19 | 45/131 | P90 a 3 px cresce da 2,41% a 2,42% e da 4,34% a 4,38% nelle due metà. |
| Orion 2018-11-12 | 115/133 | Variazioni sotto 0,01 punti percentuali; sigma discreto 0,008 pixel rispetto a 0,220 nominali. |
| Orion 2018-11-15 | 0/137 | Nessun confronto con supporto completo per il kernel di 0,671 pixel nominali. |
| M20, tre epoche | 2/16, 4/18, 3/18 | Nessuna metà dispone di almeno cinque stelle per addestramento e verifica. |

Il test isola il kernel nominale e la perdita di supporto. Rimangono da misurare la PSF empirica, le incertezze e la trasferibilità a MARS. Nessuna prova nativa PixInsight è stata eseguita.

Riprodurre con Python 3.12.14, NumPy 2.3.5, SciPy 1.16.3 e Astropy 7.2.0. Passare alla riga di comando la radice con i due dossier ZTF e un file di uscita nuovo. Due esecuzioni hanno prodotto lo stesso SHA-256 3c56dcb10a758600abbacee1296ef4e2d21904ced017086b30fae84bd26ca165.
