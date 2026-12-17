# BKL-046 · Trasferimento della correzione d'apertura sulla Trifida

Il ricalcolo riproduce le correzioni per singola esposizione. Per ogni coppia direzionale donatrice-destinazione, il termine mediano rispetto a Pan-STARRS1 è stimato usando almeno cinque stelle nei settori di addestramento della sola posa donatrice. Le stelle usate per testare la destinazione appartengono agli altri settori e sono almeno cinque. Il confronto con la correzione locale usa gli stessi dati di verifica. I pesi del filtro empirico restano quelli stimati dalla coppia contemporanea, quindi la misura trasferisce la correzione d'apertura e lascia la stima del kernel nel suo perimetro originale.

| Raggio | Rivelatore | P90 minore rispetto alla misura senza correzione | P90 minore rispetto alla correzione locale |
| --- | --- | ---: | ---: |
| 3 pixel | Stesso | 6/6 | 0/5 |
| 3 pixel | Diverso | 12/12 | 3/10 |
| 7 pixel | Stesso | 5/6 | 4/5 |
| 7 pixel | Diverso | 12/12 | 7/10 |

A 3 pixel la riduzione del P90 rispetto all'assenza di correzione è compresa fra 0,136 e 0,263 mag. Sullo stesso rivelatore, dove disponibile, la correzione locale conserva un vantaggio da 0,006 a 0,036 mag. I confronti direzionali riusano stelle e pose. I conteggi non rappresentano prove indipendenti. La conservazione del flusso assoluto e il confronto nativo restano aperti.
