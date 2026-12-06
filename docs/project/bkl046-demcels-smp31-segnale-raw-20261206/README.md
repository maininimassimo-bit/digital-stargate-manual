# SMP31, verifica della soglia sul detector grezzo S1

Tre esposizioni DECam N662 2018B-0908, tutte sul CCD 25 S1 e sull'amplificatore B. La ricerca di archivio per nome originale del file fissa gli identificativi e gli MD5 dei parent grezzi. Il controllo mette in corrispondenza raw, prodotto InstCal e maschera DQ mediante EXPNUM, CCDNUM e geometria FITS. La trasformazione da pixel calibrato a pixel grezzo usa CCDSEC, LTM, LTV, DETSEC e DATASEC. Nel confronto sulle ali prive di flag, la correlazione per la trasformazione geometrica supera 0,9998 in tutti e tre i casi ed è maggiore delle quattro alternative traslate di un pixel.

| EXPNUM | Esposizione | Picco grezzo in ADU entro 3,5 arcsec | Soglia SATURATB grezza in ADU | Pixel alla soglia o oltre | DQ 3 / DQ 4 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 809831 | 30 s | 3459 | 44935 | 0 | 0 / 0 |
| 809856 | 590,7106 s | 42979 | 44935 | 0 | 0 / 0 |
| 809850 | 800 s | 53670 | 44935 | 14 | 10 / 78 |

Nella posa 800 s tutti i 14 pixel alla soglia o oltre sono etichettati come saturi o interessati da bleeding. La posa di controllo 590,7106 s raggiunge il 95,65% della soglia grezza e conserva un margine di 1956 ADU. Questo chiarisce il confronto con la soglia strumentale nel suo sistema di misura e conferma l'assenza di pixel oltre soglia nel raggio esaminato. La linearità assoluta e il recupero del flusso reale dei nuclei saturi restano aperti.

I file FITS sono archiviati su H:. I dati pubblici si possono acquisire dagli URL esatti nei manifest. I file e gli script del riscontro consentono di ripetere il confronto con il prodotto InstCal e la DQ fissati nel rapporto delle esposizioni individuali. [Archivio NOIRLab e documentazione del formato](https://docs.astropy.org/projects/astroquery/en/stable/noirlab/noirlab.html)
