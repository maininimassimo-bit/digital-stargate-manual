# BKL-046 · Correzione del collegamento dei moduli MARS DECam v343

Il parent v343 cercava i materiali con i vecchi nomi. Il lifecycle fissato dal parent caricava inoltre le versioni precedenti del preflight e del generatore PJSR. La candidata risolve i nomi v343, collega i due moduli v343 per impronta, rende esplicito il modulo di custodia Gaia e riallinea l’impronta del parent nel launcher.

L’importazione effettiva del parent sulla VM risolve i moduli candidati, verifica il descrittore e riscontra la direttiva v8 nel generatore. La prova in sola lettura ha verificato il profilo ordinario: Windows ha respinto le due aperture in scrittura durante la custodia e lo slot 221 è rimasto assente. La protezione è stata provata con autorità simulata, senza processo PixInsight.

Il generatore usa i sorgenti fissati su O e produce un fascicolo nuovo. Lo ZIP è verificato su H e O con SHA-256 857b7fd3e041a309b1b987023361f5ec6c3dc7bf9d384a878a753b37d8ef1559. Il collaudo non ha richiesto ammissioni. La configurazione dello slot da parte di PixInsight, il ciclo con R4 e le revisioni di produzione restano da qualificare.
