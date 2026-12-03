# BKL-046 · GO-9433 · Trasferimento del contrasto nelle coppie sature

Il controllo usa le misure ePSF a due componenti sul supporto comune con DQ zero. Applica una correzione mediana in log contrasto, stimata su 41 misure di sette coppie senza saturazione al centro in nessuna posa considerata. Verifica 15 osservazioni di quattro coppie con saturazione full well al centro della primaria. Nessuna coppia valutata contribuisce alla stima della correzione.

| Metodo di confronto | P90 assoluto sulle osservazioni | Osservazioni entro il 10% | P90 assoluto delle quattro mediane di coppia |
| --- | ---: | ---: | ---: |
| Nessuna correzione | 11,32% | 10/15 | 8,33% |
| Correzione sulla stessa posa | 11,61% | 8/15 | 10,05% |
| Correzione dall'altra visita | 12,64% | 7/15 | 9,37% |

Escludendo a turno una coppia di controllo, il P90 sulle osservazioni varia da 11,29% a 12,83% per la stessa posa e da 11,61% a 13,74% per l'altra visita. Una correzione globale dedotta da nuclei integri non migliora in modo stabile il contrasto delle coppie sature in questo campione. Le pose lunghe condividono riferimenti corti e la stessa coppia può comparire più volte. Questi numeri non misurano il flusso assoluto o la completezza.

Per riprodurre usare verifica-v2.py con i rapporti della fotometria congiunta e della saturazione fisica, le dipendenze Python, protocollo.json e un nuovo output. Due esecuzioni hanno prodotto lo stesso SHA-256. Nessuna esecuzione nativa o chiusura scientifica. [Fotometria congiunta](../bkl046-go9433-flusso-componenti-20261203/README.md)
