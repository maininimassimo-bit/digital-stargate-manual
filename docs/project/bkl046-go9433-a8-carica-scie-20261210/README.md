# BKL-046 — Carica nelle scie da 340 secondi e riferimento A8

| Regione | Componente completa / A8 ×340 | Solo DQ 256 / A8 ×340 |
|---|---:|---:|
| 1071 | 86,2% | 74,7% |
| 1079 | 86,9% | 77,6% |
| 284 | 83,7% | 74,2% |
| 1152 | 91,0% | 78,3% |

Il denominatore assume una scala lineare per il tempo e usa l'apertura A8 di cinque pixel. Per 284 l'apertura da nove pixel dà 80,4% per la componente completa. Cambiare il modello di fondo lungo sposta il rapporto della componente completa di meno di un punto percentuale rispetto al modello primario in ciascuna regione.

Le regioni 1079 e 1152 condividono il medesimo picco su A8. La seconda scia registra il 4,70% di carica in più nella componente completa e lo 0,89% in più se si contano solo i pixel con DQ esattamente 256. Il confronto fra le due scie cancella il denominatore A8 comune.

I risultati riguardano il conteggio della componente connessa, con sensibilità al fondo e un'incertezza condizionale importata dalla sola fotometria A8. La misura resta da completare con l'unione di apertura e scia, i controlli di contaminazione e la verifica della scala fra le esposizioni. [Metodo di fotometria delle scie di STScI](https://spacetelescope.github.io/hst_notebooks/notebooks/ACS/acs_saturation_trails/acs_saturation_trails.html)
