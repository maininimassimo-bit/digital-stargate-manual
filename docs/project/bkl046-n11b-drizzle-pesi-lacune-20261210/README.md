# BKL-046 N11B — interazione fra pesi ERR e lacune del drizzle

La prova riproduce il rapporto di pesatura ERR sulle tre stelle ACS
e verifica 384 configurazioni di lacune controllate. Nei casi con
colonne coincidenti nessuna apertura supera il controllo. Con colonne
separate e almeno una posa valida per visita, 64 configurazioni su
96 restano misurabili con entrambi i pesi. Con entrambe le pose
richieste per visita non resta alcun confronto misurabile.

Nei 64 confronti validi il segno della variazione di concentrazione
fra visite si inverte rispetto al DQ originale in 7 casi con pesi
uguali e in 4 con pesi ERR. Passare da un peso all'altro sulle stesse
maschere delle lacune cambia il segno in 3 casi e sposta il contrasto
da -1,96 a +2,75 punti percentuali. Le lacune cambiano anche il
supporto rispetto al DQ originario. Il confronto non assegna tutta
la variazione alla scelta del peso.

Le due esecuzioni sugli FLC H: hanno prodotto gli stessi byte. Il
rapporto conserva le aperture respinte e i motivi. La conoscenza
e il registro v449 legano l'evidenza a CFA_DITHER_DRIZZLE/3. Le
sorgenti sono osservate, le lacune sono simulate e i dati ACS sono
monocromatici. Restano aperti tutti i 25 assi. Nessun avvio PixInsight.
