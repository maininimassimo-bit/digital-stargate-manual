# BKL-046 — Confronto DECam nei primi 64 pixel dal bordo

Le due coppie congelate in v511 comprendono quattro pose r InstCal da 55 s di due notti. Gli otto estratti SCI e DQ del CCD S12 sono stati verificati con SHA-256 e identità concordi. La replica rilegge gli estratti archiviati. La misura riusa il codice v510, con WCS FITS completo e maschere DQ, e addestra il modello solo sui blocchi centrali.

| Distanza dal bordo | Blocchi accoppiati per confronto | P95 relativo al segnale mediano di addestramento | Rapporto P95 con il centro della stessa coppia |
| --- | ---: | ---: | ---: |
| 0–64 px | 935–937 | 0,87–1,76% | 1,015–1,059 |
| 64–128 px | 1.226–1.227 | 0,85–1,76% | 0,990–1,053 |
| 128–256 px | 2.355–2.357 | 0,85–1,80% | 0,993–1,087 |
| Centro | 8.088–8.321 | 0,86–1,70% | 1 |

La fascia più esterna è misurabile in tutti e quattro i confronti. Si tratta di due coppie valutate con due metà centrali di addestramento, quindi il conteggio non rappresenta quattro repliche indipendenti. Il residuo aggrega scena, PSF, campionamento WCS e calibrazione. In queste pose il suo aumento al bordo è molto più piccolo del raddoppio osservato tra i master flat v509. Le due misure hanno normalizzazioni e contributi diversi, e il confronto non isola il termine di flat.

Gli estratti, il protocollo e le repliche restano archiviati sullo storage fisico. Nessuna correzione è stata applicata alle pose e nessun dato è stato elaborato in PixInsight. L'asse DIFFUSE_BACKGROUND/2 rimane aperto.

[NOIRLab Astro Data Archive, esempi delle API](https://github.com/NOAO/nat-nb)