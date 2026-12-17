# BKL-046 — Provenienza dei flag ai massimi brevi ACS10775

Il confronto usa i prodotti RAW, FLT e FLC delle due medesime pose brevi. L'identità, la durata e i byte sono vincolati dai manifest. FLT e FLC condividono la griglia del rivelatore. Le trasformazioni RAW→calibrato sono verificate sui due chip mediante LTV e RAW_LTV quando presente. I massimi RAW sono ordinamenti locali in DN, senza stima di flusso o ricalibrazione.

| Campo | Massimi confrontati | Flag 4096 al picco FLC e FLT | Tutti i flag identici entro 3 px | Massimo RAW entro 1 px |
|---|---:|---:|---:|---:|
| NGC6397 | 62 | 62 | 45 | 62 |
| NGC7078 | 430 | 430 | 331 | 429 |

Il flag al picco è presente in entrambi i prodotti calibrati. La correzione CTE del FLC non è necessaria per osservarlo in questi prodotti. La persistenza del massimo nel RAW indica che il picco esiste nel dato acquisito. Non separa sorgenti stellari, raggi cosmici o sovrapposizioni, e lo stesso RAW non costituisce una seconda acquisizione. I criteri di esclusione restano invariati. Nessuna ricostruzione di flusso, esecuzione nativa o chiusura scientifica.

La replica usa i quattro FITS RAW/FLT e i manifest archiviati su H:, il dossier FLC con intervalli verificati e il risultato di attribuzione dei flag. [Attribuzione precedente](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/ef8af617ecb83a183a17e5f37d48748465a0a7bb/docs/project/bkl046-acs10775-short-peak-flag-attribution-v1) · [Definizioni dei flag ACS](https://hst-docs.stsci.edu/acsdhb/chapter-3-acs-calibration-pipeline/3-4-calacs-processing-steps)
