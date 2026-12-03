# BKL-046 — Controlli a geometria nota per il filtro delle coppie GO-9433

Quattro profili empirici provengono da immagini corte GO-9433, uno per estensione SCI e visita. Si selezionano stelle con nucleo saturo nella corrispondente esposizione lunga e senza picchi vicini sopra il 2% nel rapporto precedente. I profili delle corte sono sottratti del fondo, raccordati al bordo e normalizzati. Una seconda componente è iniettata a posizione e rapporto di flusso assegnati. Si confrontano una scena senza troncamento e una troncata al 55% del massimo primario.

Il filtro v761 non ha segnalato la componente a 2 pixel in nessuno dei 24 casi per condizione. A 3 pixel lungo ciascun asse l’ha segnalata in 12 su 24 casi senza troncamento e in 9 su 24 con troncamento. A 6 pixel lungo ciascun asse le segnalazioni sono 24 su 24 e 21 su 24. Per ogni condizione, un controllo a stella singola su quattro ha prodotto almeno un picco non associato.

I tassi sono descrittivi del banco, con profili ed esposizioni riutilizzati. La ricerca precedente esclude una zona centrale, quindi l’assenza di picchi non esclude compagni ravvicinati. Il banco usa separazioni intere, un errore costante e un troncamento digitale controllato. Restano da verificare separazioni subpixel, rumore reale, risposta fisica e risultati nativi.

Riproduzione. Eseguire empirical-pairs.py passando la directory FITS v756, short-matches.json v757, flux-ledger.json v761 e flux-crowding.py v761. Ogni ingresso usato è verificato per SHA-256.
