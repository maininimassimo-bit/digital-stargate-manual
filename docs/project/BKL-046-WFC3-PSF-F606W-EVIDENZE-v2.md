# BKL-046 · Ali della PSF F606W in campi stellari esterni

Il confronto adatta l'ampiezza nel nucleo entro 4 pixel e valuta entrambi i modelli sugli stessi pixel delle ali fra 4 e 10 pixel. Il segnale nelle ali deve superare la soglia diagnostica fissata, che combina la quadratura degli ERR con una variazione del fondo misurata per quadrante. La soglia è un controllo di robustezza, senza significatività statistica associata.

| Campo e insieme | Supporto disponibile | Risultato |
|---|---|---|
| 47 Tuc, GO-11452, 35 s | 23 sorgenti congelate. 16 superano la soglia nelle ali, 7 su UVIS1 e 9 su UVIS2. | La PSF a fuoco variabile riduce L2 e aumenta l'errore sul flusso integrato in tutte e 16. |
| 47 Tuc, GO-11444, quattro pose da 350 s | 92 proiezioni di sorgenti. Tre sorgenti distinte qualificano in due pose. Una era già sopra soglia nella posa breve. | Il rapporto L2 varia fra 0,39 e 0,51. Il rapporto degli errori sul flusso varia fra 1,31 e 2,87. |
| Omega Centauri, GO-11452, 35 s | 110.597 picchi candidati. Nessun picco supera la selezione F606W. | Il criterio di isolamento elimina circa il 72% dei picchi. La posa resta senza confronto PSF. |
| Grande Nube di Magellano, GO-11444, sei pose da 349 s | Sei misure in tre pose di una visita. Tutte superano la soglia nelle ali. | L2 migliora in tutte e sei, il flusso integrato peggiora in cinque. L'errore assoluto mediano sul flusso passa dal 3,77% al 27,10%. |

Conserviamo il denominatore delle selezioni, le pose senza sorgenti idonee e gli errori assoluti accanto ai rapporti. Le pose di una visita condividono condizioni e calibrazione. Il risultato della Grande Nube di Magellano amplia il riscontro a un secondo campo con sorgenti idonee. La misura resta descrittiva e dipende dalla selezione.

Restano aperti PSF_PIXEL/3 e FILTER_COLOR/3. Per quantificare la trasferibilità servono visite indipendenti, incertezza propagata, criteri fra filtri e una prova PixInsight ammessa. I dati e i rapporti sono identificati tramite le impronte del [file di conoscenza](BKL-046-CONOSCENZA-PSF-F606W-v2.json). Le evidenze precedenti restano nel [rapporto v1](BKL-046-WFC3-PSF-F606W-EVIDENZE-v1.md).
