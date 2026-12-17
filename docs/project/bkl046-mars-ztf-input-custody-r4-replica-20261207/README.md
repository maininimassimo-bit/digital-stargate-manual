# BKL-046 MARS/ZTF — custodia degli ingressi nella catena R4 in replica

Il risolutore del piano v9 acquisisce gli otto ingressi e rilegge 13.766.924.000 byte. Il padre della replica conserva gli handle mentre avvia il testimone scientifico e ne verifica PID, sessione e tempo di creazione. Ricontrolla la custodia prima del testimone, durante la verifica Orion e ai due lati del terminale M20.

Un tentativo di rilascio degli ingressi con il testimone ancora attivo viene respinto. La replica conferma tutte e quattro le esportazioni XSPD, rilegge il terminale e rilascia gli ingressi dopo l'uscita ordinaria del testimone originale. Il coordinatore R4 rilascia poi la prenotazione isolata dopo l'uscita del padre. Il registro canonico è osservato in sola lettura.

La firma è effimera di laboratorio e gli stadi scientifici sono simulati. Il banco usa realmente file, handle, processi, pipe e record di replica. Restano la qualifica SCM, il collegamento al launcher operativo revisionato e l'ammissione R4 per la prova nativa. Nessuna esecuzione PixInsight o chiusura scientifica.
