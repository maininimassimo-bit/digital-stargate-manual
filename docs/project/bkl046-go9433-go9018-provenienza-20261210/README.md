# BKL-046 — Provenienza dei tempi di esposizione GO9018

I trailer HST e le intestazioni FITS dei quattro membri delle associazioni `j8c002050` e `j8c012050` identificano due esposizioni normali da 5 secondi, e due acquisizioni interrotte. Per queste ultime, l'integrazione prevista era rispettivamente di 690 e 720 secondi. Il trailer registra tempi di interruzione di 700,032 e 730,048 secondi e fissa l'integrazione a zero, con `EXPFLAG=EXCESSIVE DOWNTIME`. Gli intervalli fra inizio e fine presenti nei FITS corrispondono alla durata temporale delle acquisizioni, mentre il trailer e `EXPTIME` concordano sul tempo integrato.

Questo riscontro esclude i due membri a integrazione zero dal confronto fotometrico. Le due esposizioni normali da 5 secondi rimangono prive di un allineamento qualificato. Il problema documentato dei loro compagni di associazione non stabilisce la causa della mancata registrazione dei FITS da 5 secondi.

Le due esecuzioni dai FITS su H e K verificano separatamente dimensioni e SHA-256 e producono lo stesso riscontro. Il programma 9018 è documentato da STScI come calibrazione della stabilità del flat-field WFC. [Piani di calibrazione ACS di STScI](https://www.stsci.edu/hst/instrumentation/acs/calibration/calibration-plans)
