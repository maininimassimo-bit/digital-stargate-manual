# BKL-046 — supporto Hα/r/i con PSF nominale comune

Il protocollo è stato fissato prima del calcolo (SHA-256 661604e5ef7090962f6afb06a2e0378bb57ef67e6bf749a6e00d91b89af02ddd). Per CCD si usano SEEING in pixel e scala locale dal WCS. Il filtro gaussiano è centrato sulle coordinate subpixel di ciascun punto e la confidenza minima si applica al suo intero riquadro di supporto. Il test parte dagli stessi punti finiti con quattro vicini verificati sui FITS originali. [Supporto prima della convoluzione](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/0aade884fe6e105f90328346186c470bbac738a7) · [Descrizione strumentale VPHAS+](https://doi.org/10.1093/MNRAS/STU394)

| FWHM nominale | Confidenza minima | Reticolo a tre bande (16.641) | Centro | Alone (54) | Saturazione (40) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2″ | 90 | 10.136 | 1 | 48 | 21 |
| 3″ | 90 | 9.203 | 1 | 45 | 21 |
| 2″ | 100 | 570 | 0 | 0 | 0 |
| 3″ | 100 | 306 | 0 | 0 | 0 |

A soglia 90 rimane disponibile il centro. Il supporto NB_659 è il più ridotto nei due bracci. La tabella compressa conserva il valore filtrato e la confidenza minima di ciascuna banda per ogni punto. I conteggi sono riprodotti dalla tabella con un verificatore autonomo e i due replay da FITS coincidono.

La FWHM è nominale e il modello gaussiano non misura le ali della PSF. Il test quantifica la perdita di supporto con la regola scelta. Restano da verificare la PSF dei dati, la risposta del continuo e la ripetibilità spaziale del modello sulle nuove maschere. Zero avvii PixInsight e zero chiusure scientifiche.