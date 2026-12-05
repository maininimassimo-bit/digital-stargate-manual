# BKL-046 · Picchi secondari GO-9433 assenti nelle pose corte

Si fissano, prima della lettura delle pose lunghe, 74 sorgenti senza un picco secondario selezionato in entrambe le pose da 10 secondi. Il campione usa gli indici del catalogo a nuclei senza flag nelle due visite ed esclude le 22 componenti delle 11 coppie già risolte. Per ciascuna posa corta si esige un nucleo con rapporto fra flusso ed errore diagonale di almeno 100. È una soglia di selezione di questo confronto, distinta dalla completezza per i compagni deboli. Si mantengono le soglie del rilevatore v761 sulle pose lunghe e il raggio di un pixel per il confronto delle posizioni dopo la proiezione.

| Centro del nucleo nelle pose da 340 s | Osservazioni valide | Osservazioni con un picco secondario |
| --- | ---: | ---: |
| Saturazione full-well DQ 256 | 402 | 3 |
| DQ zero nel pixel centrale | 39 | 0 |

I tre picchi riguardano la stessa sorgente. Due ricompaiono nella stessa visita e il terzo nella seconda visita. La separazione minima dopo proiezione sulla griglia comune è 0,57 pixel fra visite. La ricorrenza è compatibile con un compagno debole emerso nelle pose lunghe. Serve un riferimento indipendente per distinguerlo da un artefatto e stimare un tasso di falsi sdoppiamenti. Le osservazioni ripetute della stessa sorgente non sono indipendenti. [Flag di qualità ACS](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/dq-flag-definitions)

Le due repliche producono un rapporto identico. Il confronto usa SCI, DQ ed ERR osservate. Nessuna prova PixInsight è stata eseguita e nessun criterio scientifico è stato chiuso.
