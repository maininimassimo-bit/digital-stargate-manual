# BKL-046. Rapporti fra bande ACS a saturazione differenziale di G191B2B

Rilettura delle sei pose ACS/WFC del programma 10054 agli stessi centri storici. Uso un raggio di 20 pixel, due anelli di fondo da 35–48 e 42–55 pixel, correzione PAM e PHOTFLAM. Per confrontare i flussi medi di banda applico le frazioni tabulate a un secondo d'arco di ACS/WFC. La previsione integra le curve WFC1 statiche con lo spettro modello e con lo spettro osservato CALSPEC. La media è pesata per il conteggio dei fotoni.

| Rapporto | Somma misurata | Scarto rispetto a CALSPEC |
|---|---:|---:|
| F606W/F660N, DQ256 conservato | 1,6409–1,6413 | +0,87% a +0,99% |
| F606W/F660N, DQ256 escluso | 1,4086–1,4094 | −13,40% a −13,28% |
| F658N/F660N, controllo senza saturazione | 0,9927–0,9928 | +0,71% a +0,86% |

Ogni valore osservato usa le due pose della stessa banda. Gli intervalli raccolgono le due stime del fondo e le due previsioni CALSPEC. I due spettri condividono la calibrazione e non sono riferimenti indipendenti. Le curve statiche e l'energia racchiusa tabulata approssimano la risposta storica. La prova non corregge la CTE, non inferisce la carica del singolo pixel saturo e non dimostra l'accuratezza a livello di popolazione o di un sensore CFA. Nessun avvio PixInsight.

Riproduzione su DSG-Shared con Python 3.12, Astropy 7.2.0 e NumPy 2.3.5. Passare a misura.py la directory delle dipendenze, BKL046-ACS-G191B2B-saturazione-per-banda-v1, BKL046-ACS-G191B2B-controllo-storico-v1, wfc1_newpam.fits da BKL046-G191B2B-F606W-9661-recupero-v1, la directory delle curve VOT, il protocollo e un nuovo percorso di rapporto. I due spettri sono accanto al protocollo. Le due esecuzioni hanno prodotto rapporti byte-identici.

Fonti. CALSPEC https://www.stsci.edu/hst/instrumentation/reference-data-for-calibration-and-tools/astronomical-catalogs/calspec. Tabella ACS WFC https://hst-docs.stsci.edu/acsdhb/chapter-5-acs-data-analysis/5-1-photometry. I metadati dei VOT indicano le curve SVO calcolate con stsynphot WFC1.
