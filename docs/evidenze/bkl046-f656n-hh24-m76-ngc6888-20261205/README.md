# BKL-046 · F656N · HH 24, M 76 e NGC 6888

La selezione da MAST usa coppie di date diverse, separate per campo e con puntamenti entro 120 arcsec. Cinque abbinamenti di dataset pubblici entrano nel confronto. Per i candidati a campo intero si leggono le intestazioni SCI dei due chip. HH 24 e M 76 rimangono sotto la soglia geometrica di 20 per gruppo. NGC 6888 ha sei coppie che raggiungono quella soglia nel conteggio geometrico sommato dei due chip. [Archivio HST MAST](https://archive.stsci.edu/missions-and-data/hst)

La prima coppia NGC 6888 è stata congelata prima di leggere i pixel. Entrambe le pose sono da 800 s. Il WCS completo verifica 100 sorgenti distinte con 38, 30 e 32 per gruppo. In entrambe le immagini si richiede DQ uguale a zero. Nessuna sorgente conserva tutto il supporto ai raggi 1,85, 3 o 5,6 pixel.

A 3 pixel, il bit 4096 è presente nella prima posa in tutte le 100 finestre e nella seconda in 7. Ignorare solo quel bit a fini diagnostici recupererebbe sei sorgenti, suddivise 3, 2 e 1. Il bit identifica un rigetto in riduzione. Il test non attribuisce una causa fisica ai rigetti e non modifica la maschera. Le altre cinque coppie geometricamente interessanti vanno valutate sui loro pixel. [Flag DQ WFC3](https://hst-docs.stsci.edu/wfc3ihb/appendix-e-reduction-and-calibration-of-wfc3-data/e-2-the-stsci-reduction-and-calibration-pipeline)

Le repliche della geometria, della maschera e della diagnosi dei bit coincidono byte per byte. I due FLC integrali sono archiviati su H:. Nessuna verifica di copertura degli intervalli completata.
