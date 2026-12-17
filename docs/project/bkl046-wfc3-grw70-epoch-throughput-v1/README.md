# BKL-046 · Correzione per l’epoca delle otto visite di GRW+70°5824

Ho mantenuto fissi i flussi osservati, l’energia racchiusa e i quattro modelli di risposta del confronto precedente. Per ciascuno dei 24 FITS ho usato il suo MJD di inizio. I sei file STScI `_mjd_008`, uno per chip e filtro, coprono tutte le epoche con le colonne MJD 55008 e 55738. La prova interpola linearmente fra le colonne a ogni lunghezza d’onda, senza spostamento spettrale né estrapolazione, e applica il rapporto con la risposta del 26 giugno 2009 al throughput di sistema. [Calibrazione UVIS STScI](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/photometric-calibration/uvis-photometric-calibration.html) · [Interpolazione STsynphot](https://stsynphot.readthedocs.io/en/latest/api/stsynphot.spectrum.interpolate_spectral_element.html) · [Confronto di riferimento](../bkl046-wfc3-grw70-observed-system-color-v1/README.md)

La correzione temporale sposta di al massimo 1,202 millimagnitudini le previsioni individuali dei quattro modelli. Il controllo a epoca fissa riproduce le previsioni archiviate entro 4,55 × 10⁻¹³ mmag. I due ordini di quadratura concordano e nessun peso fotonico è stato escluso nel dominio da 2.000 a 10.900 Å.

| Colore, raggio 10 px | Residuo mediano assoluto ufficiale, fisso | Residuo mediano assoluto ufficiale, per epoca |
| --- | ---: | ---: |
| F438W − F606W | 10,58 mmag | 10,78 mmag |
| F438W − F814W | 8,47 mmag | 8,26 mmag |
| F606W − F814W | 12,52 mmag | 13,05 mmag |

A 10 pixel il modello col minore residuo mediano assoluto resta quello ufficiale per F438W − F606W, la perturbazione con entrambi i componenti 002 per F438W − F814W e quella con la sola QE 002 per F606W − F814W. Le otto visite ripetono una sola stella in un intervallo limitato. La correzione temporale migliora il controllo dei riferimenti, e l’asse FILTER_COLOR/2 resta aperto per il confronto su altre sorgenti e la stima delle incertezze. [Protocollo](protocollo.json) · [Rapporto per visita](riscontro.json)
