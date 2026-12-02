# BKL-046. Flussi DECam su riduzioni della stessa posa v398

Le quattro maschere DQ LS9 corrispondono alle immagini SCI per posa, versione, filtro, CCD e dimensioni. Le coordinate WCS di SCI e DQ concordano entro 0,01 pixel sulle stelle congelate. Le 13 misure stellari in g superano i controlli in entrambe le riduzioni. Il calcolo riproduce i valori originali a cinque pixel, senza applicare conversioni di guadagno.

Le mediane LS9 meno V1 delle magnitudini strumentali per posa variano da −0,00694 a +0,00121 mag. Per la posa 791385, l'unica con entrambi i punti zero, il contributo di +0,008 mag da MAGZERO porta la mediana calibrata a +0,00730 mag. Le altre tre pose restano confronti strumentali, senza trasferire lo zero point V1 alla riduzione LS9.

La prova limita l'effetto della scelta tra queste due riduzioni nei pixel misurati. Non attribuisce la causa dello scarto tra campi o la validità assoluta degli header. Gli avvisi Astropy riguardano keyword non standard. Le repliche sono identiche. Nessun avvio PixInsight e nessuna chiusura scientifica.

[NSF NOIRLab Astro Data Archive](https://astroarchive.noirlab.edu/)