# BKL-051 F06 · Provenienza temporale della lista da 336 pose

Collaudo offline della lista per revisione da 336 pose, vincolata
dall'impronta SHA-256
263ec43ff4c0ad7c6f3fc05097550a0823715240b1943913396b8b19305da807.
Per ciascuna sessione il confronto verifica 168 pose, 28 pause tra
la posa precedente e la prima posa di risposta, e l'associazione
dei fronti al numero d'ordine e alla storia del blocco. Gli ingressi
sono sintetici e contengono una deriva simulata di 4 ppm.

Il banco ha respinto 17 alterazioni e, in aggiunta, la lista da
288 pose. I casi comprendono un falso numero canonico nel secondo
quartetto, l'ordine di riconnessione spostato e un fronte mancante.
Due esecuzioni hanno prodotto SHA-256 identico
eb6d3c4bbb763a69fd0c5c1e754c3418c2d32d0bfb0ddb607bd61f6d83de69ac.
La massima larghezza simulata di un intervallo di pausa è 0,255 ms.
Restano da verificare il collegamento al Trigger Out e l'associazione
agli originali XISF per la lista estesa, oltre ai tempi fisici.
