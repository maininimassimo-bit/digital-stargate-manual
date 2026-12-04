# BKL-046 · Risposta del rilevatore GO-9433 a compagni iniettati

Il rilevatore congelato viene applicato alle 441 pose di controllo valide, distribuite su 74 stelle distinte. Prima di ogni iniezione si conservano selezione, soglie, centro, flags e nei conteggi si escludono eventuali massimi gia presenti entro un pixel dalla posizione artificiale. Le iniezioni usano l'ePSF ACS/WFC F606W e la correzione di area locale, a separazioni di 4, 7 e 9 pixel nelle quattro direzioni cardinali. La coincidenza con il rapporto originale senza iniezioni e verificata.

A 2,4 elettroni/s non viene recuperata alcuna iniezione sulle 4.824 prove con nucleo saturo o sulle 468 con pixel centrale senza flag. Sui nuclei saturi a 18 elettroni/s si recuperano 389, 15 e 4 casi su 1.608 per separazione. A 40 elettroni/s si recuperano 1.005, 1.433 e 1.424 su 1.608. La capacita del rilevatore varia con flusso e separazione. Il riscontro a 18 elettroni/s non e trasferibile fra separazioni.

Le prove riutilizzano pose e stelle e conservano i piani DQ ed ERR osservati. L'iniezione aggiunge solo il profilo atteso, senza simulare ulteriore rumore di conteggio o ricalcolare la risposta del rivelatore. La misura e una caratterizzazione condizionata del rilevatore e non produce un tasso di falsi sdoppiamenti. Nessuna prova PixInsight.
