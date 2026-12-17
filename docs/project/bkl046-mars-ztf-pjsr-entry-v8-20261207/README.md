# BKL-046 MARS/ZTF — ingresso PJSR candidato v8

L'ingresso prova l'ammissione, gli ingressi vincolati e l'isolamento del profilo prima di aprire la pipe XSPD. L'endpoint del profilo è distinto da quello delle ricevute Orion–M20. L'ingresso collega le due operazioni di profilo al driver scientifico v7, esegue un solo tentativo e chiude il canale dopo l'esito. Mantiene l'errore originale in caso di guasto durante la chiusura.

La replica usa l'ingresso e il chiamante PJSR esatti. Il soggetto della fixture coincide con quello già vincolato nel driver v7. Il caso nominale ottiene quattro ricevute XSPD dal padre e completa la sequenza Orion–M20 simulata. Una QE alterata o una modifica dei byte prima della custodia blocca il caso M20 prima di MGC. La replica respinge un processo estraneo sulla pipe e un secondo avvio dello stesso ingresso. Due assemblaggi e due collaudi producono gli stessi byte.

Le pipe di profilo, gli handle e i file NTFS sono reali. FilterManager, API File di PixInsight e stadi scientifici sono simulati. Restano da collegare il piano nativo esatto, il supervisore R4 e la qualifica SCM, poi da revisionare il pacchetto da ammettere. Nessuna esecuzione PixInsight o chiusura scientifica.
