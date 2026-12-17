# BKL-046 · Covarianza GaiaXPy su nove sorgenti Gaia DR3 con riferimento NGSL

La prova usa le nove righe originali BP/RP del confronto NGSL v575. Gli input CSV, il disegno precedente e le tre wheel sono verificati per SHA‑256. Le versioni GaiaXPy 2.1.2, 2.1.5 e 2.2.0 sono isolate in processi con le stesse dipendenze. Le calibrazioni leggono file locali e il controllo del runtime nega le connessioni.

Le tre versioni restituiscono esattamente la stessa griglia, gli stessi flussi e gli stessi errori marginali. Le due release 2.1.x coincidono anche nelle correlazioni. La correlazione ha un autovalore inferiore a −10⁻⁸ in otto sorgenti su nove con le release 2.1.x e in zero su nove con 2.2.0. Il valore storico più negativo è −0,1250. Tutti i minimi osservati in 2.2.0 rimangono compatibili con l'arrotondamento numerico su questo campione.

Nella banda 600–700 nm le versioni 2.1.x danno una deviazione standard formale inferiore dello 0,025–4,11% a 2.2.0, a seconda della sorgente. Nelle altre cinque bande prefissate le deviazioni standard coincidono entro la precisione numerica. Un calcolo distinto ha ricostruito la deviazione standard relativa della 2.2.0 nelle 54 combinazioni sorgente–banda e ha verificato il confronto v575 con scarto relativo massimo 1,78 × 10⁻¹⁵.

Il risultato riguarda l'API GaiaXPy, le sorgenti archiviate e le sei bande del confronto. Le misure riguardano l'incertezza formale e non attestano una scala fotometrica fisica indipendente. La validazione nativa PixInsight resta separata.

[Riscontro a tre versioni](riscontro.json) · [Controllo di v575](riscontro-rilettura-v575.json) · [Primo caso reale](../bkl046-gaiaxpy-api-confronto-versioni-20261204/README.md)