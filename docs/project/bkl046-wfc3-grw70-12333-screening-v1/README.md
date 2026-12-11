# BKL-046 · Verifica delle visite WFC3 di GRW+70°5824 nel programma 12333

Ho esaminato tutte le 20 visite del programma 12333 nel catalogo congelato per F438W, F606W e F814W. Le 60 associazioni MAST hanno fornito 120 FLC distinti. Il campione è disgiunto da 11907, 11426 e 12698. Mantengo i criteri su qualità dei pixel, raggi di 5 e 10 pixel, chip, dither e intervallo temporale. [Piano HST ciclo 18](https://hst-docs.stsci.edu/wfc3ihb/appendix-e-reduction-and-calibration-of-wfc3-data/e-5-the-cycle-18-calibration-plan) · [Ricevuta MAST](acquisizione.json)

La posizione Gaia propagata sposta il centro iniziale di 1,79 pixel in mediana sulle 116 pose con seme d’intestazione. Nelle 36 triplette strutturalmente complete, 18 su ciascun chip, la centratura fra bande trova candidati in tutte le bande. Nessuna delle 108 pose supera entrambi i raggi. I rifiuti sono 59 per supporto delle aperture, 48 per DQ nel nucleo e uno per disaccordo fra le predizioni del centro. Il bit dei pixel caldi compare in 37 dei 48 nuclei respinti. Nessuno dei 48 riporta un bit di saturazione. [Riscontro Gaia](riscontro-gaia.json) · [Tabella DQ STScI](https://hst-docs.stsci.edu/wfc3ihb/appendix-e-reduction-and-calibration-of-wfc3-data/e-2-the-stsci-reduction-and-calibration-pipeline)

Nessuna visita fornisce una tripletta FLC valida con chip e dither uguali. Il campione non aggiunge una visita per il trasferimento della correzione d’apertura. FILTER_COLOR/2 resta aperto. Entrambi i rapporti sono riproducibili dallo ZIP con NumPy 2.3.5 e Astropy 7.2.0.

