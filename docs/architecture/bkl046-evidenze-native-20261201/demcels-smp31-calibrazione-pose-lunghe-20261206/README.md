# SMP31, calibrazione stellare sulle pose lunghe DECam N662

Il confronto usa i CCD InstCal e le maschere DQ delle sei pose da 30 s e delle otto pose da 800 s. Sono state selezionate 30 sorgenti Gaia DR3, ripartite prima delle misure in 15 sorgenti per stimare il modello e 15 riservate alla verifica. I rapporti usano flussi stellari per secondo misurati in un'apertura di raggio 2,5 arcsec. Ogni stima richiede almeno tre stelle di calibrazione e due stelle di verifica comuni. Il flusso della nebulosa è escluso dal calcolo.

- Scala relativa stimabile per 47 delle 48 coppie e per tutte e otto le pose lunghe con almeno un riferimento breve. Sulle stelle riservate, il residuo assoluto mediano è 2,78% e il massimo è 14,32%. Le coppie condividono esposizioni e stelle. Queste statistiche descrittive non stimano un'incertezza indipendente.
- Differenza di covarianza della PSF stimabile in 44 coppie. In 17 coppie la scala è disponibile e la differenza ammette il solo allargamento della posa breve secondo il criterio dello script. Ogni posa lunga ha almeno una coppia di questo tipo.
- I candidati sono utilizzabili per progettare un confronto sulle ali osservate. Il nucleo saturo delle pose lunghe resta privo di una misura diretta e i contributori esatti dei mosaici non sono stati verificati. La calibrazione è relativa. Nessun recupero delle pose lunghe o criterio di chiusura scientifica è attestato.

Il rapporto completo registra sorgenti, misure, coppie ed esiti individuali. La sintesi si ricava con riassumi.py. Gli identificativi e le impronte delle evidenze in ingresso sono nel rapporto e nello script.
