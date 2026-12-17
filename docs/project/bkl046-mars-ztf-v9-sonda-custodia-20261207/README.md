# BKL-046 MARS/ZTF v9, custodia delle misure di orientamento

Il compilatore associa i due FITS esatti, lo script, il profilo e il canale di osservazione alla prenotazione R4 della sonda. Il supervisore ricontrolla l'identita del processo e il registro a ogni messaggio, verifica la soluzione di orientamento indipendentemente e registra una ricevuta con creazione del processo, impronta dello script e misure grezze. La ricevuta viene riletta prima del riscontro al client.

Il collaudo ha usato un canale locale reale e il codice del coordinatore R4 installato in un registro di replica. Il testimone ha inviato misure simulate da pixel e coordinate WCS dei FITS autentici. I casi con PID diverso, sequenza alterata, perdita del contesto o convenzione ambigua hanno impedito la ricevuta.

La prova positiva non ha avviato PixInsight. Restano la qualifica del launcher nativo, chiusura e rilascio del processo PixInsight effettivo, e le revisioni ARB/RQ. Il registro canonico e rimasto intatto.
