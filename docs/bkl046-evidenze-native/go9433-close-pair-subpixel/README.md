# BKL-046 — Coppie GO-9433 a separazione subpixel

Il banco riusa i quattro profili empirici congelati del controllo a separazione intera. La seconda componente viene traslata con pesi bilineari, conservando il flusso totale del profilo. La simulazione aggiunge rumore di Poisson e una componente gaussiana con scala stimata dall’anello di fondo delle esposizioni corte. Ogni coppia di scenari riceve la stessa realizzazione prima dell’eventuale troncamento digitale.

A 2,25 pixel il filtro non rileva alcun compagno. A 3,25 pixel ne rileva 71 su 144 senza troncamento e 49 su 144 con troncamento. A 6 pixel ne rileva 144 su 144 senza troncamento e 122 su 144 con troncamento. In entrambe le condizioni, 4 dei 12 controlli a stella singola contengono un picco non associato.

I tassi sono descrittivi del banco, con profili ed esposizioni condivisi. Il rumore è simulato e non conserva la covarianza dei pixel misurata sul rivelatore. Il troncamento è digitale. Il riscontro riguarda il filtro v761 e contribuisce a SATURATION_BLEND/2. La prova in PixInsight e la qualifica su coppie osservate restano aperte.

Per riprodurre, eseguire subpixel-pairs.py con gli stessi quattro argomenti del banco a separazione intera. Il seme fisso è registrato nel rapporto.
