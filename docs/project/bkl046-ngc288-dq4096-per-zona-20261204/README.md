# BKL-046 · NGC 288, dove il bit 4096 impedisce la misura

Il confronto ricalcola le stesse 64 combinazioni stella–posa con tutte le otto combinazioni delle tre zone. Cambia soltanto il bit 4096 in memoria. Le zone sono il nucleo fino a 3 pixel, il resto dell’apertura fino a 12 pixel e l’unione degli anelli di fondo 16–22 e 20–28 pixel. Restano fissati SCI, gli altri bit DQ, geometria, PAM, soglie e pose brevi di riferimento. Gli estremi riproducono il caso FLT originale e il confronto con CALACS standalone.

| Zona in cui viene tolto il bit | Misure valide su 64 | Recuperi | Massimo scarto di flusso sulle 41 misure di partenza |
| --- | ---: | ---: | ---: |
| Nessuna | 41 | 0 | 0% |
| Solo nucleo | 49 | 8 | 0% |
| Solo resto dell’apertura | 43 | 2 | 0,73233% |
| Intera apertura | 51 | 10 | 0,73233% |
| Solo anelli di fondo | 41 | 0 | 0,03228% |
| Intera apertura e anelli di fondo | 51 | 10 | 0,73191% |

Gli otto recuperi del nucleo e i due del resto dell’apertura sono disgiunti e coincidono con i dieci recuperi ottenuti intervenendo su tutta l’apertura. Tutte le misure valide rimangono entro il 5% rispetto alle due pose brevi con entrambi gli anelli. Le combinazioni intermedie sono nel JSON.

Il test individua le zone che determinano i recuperi per questo campione. Una decisione sull’uso scientifico del bit richiede ancora verifica fisica dei pixel e prova con le routine native. Due esecuzioni, con gli originali su H e su O, producono lo stesso rapporto.

Passare a verifica.py la directory della fotometria congelata, la directory degli otto FLT originali, il rapporto JSON del confronto con le maschere del replay, la directory delle dipendenze Python e un percorso JSON di uscita nuovo. [Confronto con le maschere del replay AstroDrizzle](../bkl046-ngc288-rigioco-maschere-fotometria-20261204/README.md)
