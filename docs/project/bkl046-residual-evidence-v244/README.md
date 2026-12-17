# BKL-046 — Soluzioni astrometriche conservate nei FITS P330E

Il confronto applica ogni soluzione SIPWCS incorporata nei FITS alla posizione Gaia propagata alla rispettiva epoca, con verifica di andata e ritorno. Astropy avvisa che le estensioni che contengono soltanto header hanno due assi WCS e nessun array di immagine. I controlli geometrici usano le dimensioni dell'estensione SCI corrispondente.

Nell'esposizione di riferimento F300X ie6y54a4q, il WCS SCI e i tre headerlet danno le stesse posizioni ai tre punti Gaia del test esplorativo. Nei tre headerlet il numero di associazioni dichiarato è zero. Lo scarto mediano fra previsione e picchi nelle pose trattenute è 4,12 pixel con ciascuna soluzione.

Negli otto subarray la separazione fra le posizioni Gaia proiettate è al massimo 0,044 pixel nella visita ifi511 e inferiore a 0,000001 pixel nella visita ifqj11. La piccola separazione misura l'accordo fra soluzioni conservate e non costituisce una misura dell'errore astrometrico assoluto. Rimane da verificare il trasferimento tra visite con riferimenti misurati indipendentemente. Zero chiusure scientifiche. [Manuale WFC3](https://hst-docs.stsci.edu/wfc3dhb/chapter-9-wfc3-data-analysis/9-2-astrometry)
