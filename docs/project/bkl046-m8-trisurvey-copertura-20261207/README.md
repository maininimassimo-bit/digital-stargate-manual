# BKL-046 · Campo indipendente M8 e copertura VPHAS+, ZTF e SHASSA

Il reticolo quadrato da 0,32° è centrato sulle coordinate ICRS di M8 riportate da SIMBAD. Il centro dista 0,993° dal centro del confronto M20 e i domini analizzati non si sovrappongono. La query ESO restituisce 27 immagini VPHAS+ in tre bande. Il filtro ZTF conserva 214 esposizioni del campo 282, CCD 7 Q2, su 7 notti nel 2018 e 19 nel 2019.

Si verificano 25 triple NB_659/r/i con esposizioni entro 115 minuti e sovrapposizione ai due anni ZTF. La tripla con maggior supporto ha intervallo di 29,01 minuti. Con almeno 20 campioni su 25 per cella e almeno due notti geometricamente valide per campione in ciascun anno, conserva 874 celle, 21.592 campioni, 366 pixel sul campo SHASSA 119 e 361 sul 153. La geometria supera il riferimento di 250 pixel. La misura resta da ripetere con le maschere, i pesi e la PSF.

DataLink identifica le tre mappe dei pesi. I ritagli SODA di scienza, 406×406 pixel, sono leggibili e contengono il centro di M8 sullo stesso CCD OmegaCAM 79 osservato l'11 giugno 2012. I pixel delle mappe dei pesi e i FITS ZTF restano da verificare. Nessuna fotometria diffusa, esecuzione nativa o chiusura scientifica.

I due rapporti geometrici e le doppie letture dei ritagli coincidono per SHA-256. Gli archivi H/K includono le query, le risposte e i tre FITS centrali. Riproduzione con `copertura.py O:\ <cartella-fonti> <rapporto>` e `verifica-eso.py O:\ <cartella-fonti>`.

- [Coordinate SIMBAD di M8](https://simbad.cds.unistra.fr/simbad/sim-id?Ident=M+8)
- [Accesso programmatico ESO](https://www.eso.org/cms/eso-data/programmatic-access.html)
- [Archivio ZTF di IRSA](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html)