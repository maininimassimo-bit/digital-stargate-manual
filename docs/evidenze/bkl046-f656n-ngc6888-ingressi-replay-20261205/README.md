# BKL-046 · NGC 6888 F656N · ingressi per ricostruire la maschera

Archiviati e verificati per SHA-256 cinque FLT e cinque FLC sulle due
associazioni già identificate. Verificata anche la tabella ufficiale
2ck18260i_mdz.fits, con SHA-256
8b100756d7907510481482a2cb7a2b0151b064c6703eb90dbe4f1506ce76f9cc.
È la tabella dichiarata nei dieci prodotti. La riga 42 per F656N
specifica soglia di numerosità 2, crbit 4096 e maschera 336 in drizzle
separato e finale. I log delle due associazioni indicano la stessa riga
per entrambe le cardinalità effettive, rispettivamente tre e due pose.

Le WCS attive coincidono fra FLT e FLC della stessa esposizione su una
griglia di 25 punti per chip alla precisione registrata di 10^-8 mas.
Anche gli hash delle otto matrici di distorsione incorporate
coincidono per ogni coppia. La prima visita usa IDC_2731450pi-GSC240,
la seconda IDC_2731450pi-FIT_REL_GAIAeDR3. I nomi e le impronte delle
intestazioni complete permettono un confronto ulteriore.
Questo controllo riguarda le WCS archiviate. L'identità delle WCS a
monte del passaggio che ha generato le maschere rimane da dimostrare.

Due verifiche dei dieci prodotti hanno dato lo stesso SHA-256
40b17463ee792077fb1c140556a0ac4520f8e1b81a974b6f21cc779c51f87d22.
Gli originali restano archiviati su H:. Il replay deve lavorare su
copie nuove e confrontare il bit 4096 rigenerato con ogni DQ originale.

- [Tabella di riferimento STScI CRDS](https://hst-crds.stsci.edu/unchecked_get/references/hst/2ck18260i_mdz.fits)
- [Uso delle distorsioni e di MDRIZTAB in AstroDrizzle](https://hst-docs.stsci.edu/drizzpac/chapter-4-astrometric-information-in-the-header/4-3-distortion-information-in-pipeline-calibrated-images)
