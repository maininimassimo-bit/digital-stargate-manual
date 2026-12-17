# BKL-046 · Struttura spettrale Hα nella zona comune di 30 Doradus

È stato riletto il cubo MUSE ESO con l'impronta archiviata. Nei sei blocchi di 5×5 spaxel già fissati, il centro previsto di Hα è stato calcolato dalla velocità locale di [N II] 6583. Il continuo lineare è stato stimato sulle bande da 6 a 10 Å ai due lati. La misura trattiene soltanto gli spaxel con DATA finito e STAT finito e positivo in tutti i canali del confronto.

Nella zona [224,288] il residuo spettrale ha due massimi campionati a 6566,24 e 6569,99 Å. Il canale intermedio a 6568,74 Å è sotto il continuo stimato in 25 spaxel su 25, mentre quello a 6567,49 Å è sotto il continuo in 24 su 25. Nelle quattro zone di controllo analizzabili l'integrale del nucleo è positivo e maggiore di quello delle ali. Un quinto controllo ha copertura comune insufficiente.

L'integrazione diretta nella zona comune resta positiva in tutti i 25 spaxel e per le tre finestre fissate, da 3,72 a 4,54 milioni nelle unità di flusso integrate del cubo. L'omissione di un singolo spaxel lascia il segno positivo in ogni caso. Il risultato documenta la forma del profilo e la sua ripetizione spaziale. L'origine del minimo centrale e la calibrazione del flusso rimangono aperte. Non sono state stimate incertezze che includano covarianza spaziale o PSF.

Per riprodurre usare verifica.py con cartella di uscita, runtime con NumPy e Astropy e radice dell'archivio coordinatore. Nessuna prova PixInsight.
