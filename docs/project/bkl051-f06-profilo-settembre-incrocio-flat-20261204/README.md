# BKL-051 F06 · Il profilo dei dark nei flat della stessa sessione

Il calcolo rilegge 20 dark e 16 flat originali del 16 settembre 2026. Per ciascun filtro usa un profilo costruito esclusivamente dai dark degli altri tre gruppi. Nei quattro flat del gruppo confronta ogni posa con la mediana delle altre tre, sia in ADU originali, sia dopo aver portato le pose allo stesso livello medio nella zona interna. Il rango è basato sulla proiezione firmata del profilo per riga, omettendo 64 righe per bordo e considerando periodi spaziali di almeno 256 righe. [Analisi delle scale nei dark](../bkl051-f06-profilo-settembre-scale-righe-20261204/README.md)

| Filtro | Prima posa conservata | Rango in ADU originali | Rango dopo normalizzazione | Correlazione dopo normalizzazione |
| --- | --- | ---: | ---: | ---: |
| Blu | CAL-062 | 1 | 1 | +0,606 |
| Green | CAL-069 | 1 | 1 | +0,522 |
| L-Pro | CAL-050 | 3 | 3 | −0,093 |
| Red | CAL-055 | 4 | 4 | −0,461 |

La ricorrenza osservata nei dark non si trasferisce in modo uniforme ai flat. Per Blu e Green la correlazione sull'intero profilo normalizzato scende rispettivamente a +0,073 e +0,086. Il confronto riguarda le prime pose conservate di ogni filtro e supporta un'analisi distinta di dark e flat nelle future acquisizioni controllate. Variabilità dell'illuminazione, seriale del sensore e cronologia continua della camera restano da verificare.

I due rapporti replicati sono archiviati su K. Il verificatore accetta i percorsi dei pacchetti Astropy/NumPy e SciPy e un nuovo output JSON. Zero avvii di PixInsight e zero chiusure scientifiche.
