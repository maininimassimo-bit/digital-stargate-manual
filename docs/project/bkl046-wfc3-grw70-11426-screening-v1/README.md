# BKL-046 · GRW+70°5824 nel programma WFC3 11426

Ho esaminato tutte le 14 visite GRW+70°5824 del programma 11426 presenti nel catalogo congelato nelle bande F438W, F606W e F814W. I 43 record includono due prodotti individuali di iaaua1. Ho verificato gli 84 FLC distinti con il limite di puntamento, i veto DQ, le aperture 5 e 10 pixel e lo stesso intervallo temporale del precedente censimento. Per ciascun download controllo anche la lunghezza pubblicata da MAST, incluso il FITS a pieno formato da 168.577.920 byte. [Piano HST 11426](https://hst-docs.stsci.edu/wfc3ihb/appendix-e-reduction-and-calibration-of-wfc3-data/e-3-the-smov-calibration-plan) · [Protocollo](protocollo.json)

Dodici pose superano i controlli di entrambe le aperture, cinque sul chip UVIS1 e sette su UVIS2. Trentadue sono respinte per scarto del picco, 31 per supporto dell’apertura, tre per DQ nel nucleo e sei per incongruenza fra EXPSTART e l’intervallo di catalogo. Su UVIS1 nessuna delle pose F438W supera tutti i controlli. Nella visita iaaua1, le pose valide F438W e F606W sono a offset (0,099186, 0,10577), mentre F814W è a (0, 0). [Riscontro](riscontro.json)

Nessuna visita fornisce una tripletta FLC valida con chip e dither uguali. Le due visite UVIS1 del programma 11907 restano il riferimento congelato. Il nuovo campione non consente di misurare il trasferimento a una visita indipendente, e FILTER_COLOR/2 resta aperto. [Riconciliazione](riconciliazione.json)

Lo ZIP contiene FITS, risposte di MAST, mappe PAM e gli script. Il replay offline usa NumPy 2.3.5 e Astropy 7.2.0.

