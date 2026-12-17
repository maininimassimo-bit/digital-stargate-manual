# BKL-046 · Riscontro osservativo delle curve WFC3 con GRW+70°5824

Ho riletto i rapporti fotometrici e le ricevute dei FITS pubblici del programma 11907. Delle 70 visite con lo stesso metodo di centratura, otto hanno tutte e tre le bande misurate ai raggi 5 e 10 pixel. Sei sono su UVIS2 e due su UVIS1. Le altre 62 visite sono conservate come escluse. Il confronto usa le misure già ammesse dal metodo a centro previsto dalle altre bande. [Spettro CALSPEC STScI](https://www.stsci.edu/hst/instrumentation/reference-data-for-calibration-and-tools/astronomical-catalogs/calspec)

Per ciascun ingresso ho riletto PHOTFLAM e la scalatura FLUXCORR del chip. Ho ricavato il tasso di conteggio nella scala del rivelatore e corretto per l’energia racchiusa tabulata per chip, filtro e raggio. La previsione integra lo spettro CALSPEC di GRW+70°5824 sul throughput totale WFC3 di riferimento del 26 giugno 2009 e sulle tre perturbazioni 002/003 già fissate. Le osservazioni sono comprese tra MJD 55080,58 e 55399,18. Il confronto non applica una correzione temporale e non adatta i modelli alle osservazioni. [Calibrazione dei chip](https://hst-docs.stsci.edu/wfc3dhb/chapter-9-wfc3-data-analysis/9-1-photometry) · [Curve di sistema](https://www.stsci.edu/hst/instrumentation/wfc3/performance/throughputs) · [Prova delle perturbazioni](../bkl046-wfc3-system-response-perturbations-v1/README.md)

Residuo mediano assoluto tra colore osservato e previsto a 10 pixel, in millimagnitudini.

| Colore | Sistema ufficiale | Solo filtro 002 | Solo QE 002 | Entrambi 002 |
| --- | ---: | ---: | ---: | ---: |
| F438W − F606W | 10,58 | 10,63 | 27,78 | 27,01 |
| F438W − F814W | 8,47 | 28,85 | 22,09 | 2,35 |
| F606W − F814W | 12,52 | 23,43 | 10,54 | 26,08 |

Per il sistema ufficiale, a 5 pixel le mediane assolute corrispondenti sono 16,41, 17,31 e 25,36 mmag. La variante col residuo minore cambia col colore e non costituisce una selezione validata del modello. Le visite ripetono una sola stella standard e le differenze legate al raggio e all’epoca restano nel confronto. L’asse FILTER_COLOR/2 resta aperto. Le due esecuzioni hanno prodotto gli stessi byte. [Protocollo](protocollo.json) · [Riscontri per visita](riscontro.json)
