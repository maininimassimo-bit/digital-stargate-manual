# BKL-046 | Fondo differenziale di Orione e Cigno con due riferimenti osservati

Il controllo riproduce byte per byte i rapporti di trasferimento sui due campi. Per ciascuno, confronta le sei differenze delle quattro visite nei quattro settori esclusi a turno. I campioni, le maschere DQ e le normalizzazioni fotometriche restano identici. Il riferimento a offset costante usa un solo termine per visita, stimato sui tre settori di addestramento col medesimo vincolo di somma zero. I piani affini usano rispettivamente minimi quadrati oppure Huber a 1 e 0,75 scale robuste.

| Campo | P90 mediano del solo offset rispetto al grezzo | P90 mediano del piano ai minimi quadrati rispetto al solo offset | Confronti migliorati dal piano | Peggior aumento rispetto al solo offset |
| --- | ---: | ---: | ---: | ---: |
| Orione | 1,57% | 16,28% | 23/24 | 20,48% |
| Cigno | 0,83% | 60,91% | 17/24 | 60,96% |

I rapporti sono le mediane dei rapporti appaiati per differenza tra visite e settore escluso. Tutti i piani riducono P50, P90 e P95 rispetto alle differenze non corrette, in tutti i confronti. Entrambe le varianti Huber mantengono gli stessi conteggi di miglioramento del P90 rispetto al solo offset. Il beneficio del piano oltre la componente costante è quindi più uniforme in Orione. Nel Cigno, i peggioramenti di Huber rispetto ai minimi quadrati già rilevati non implicano un peggioramento rispetto alle pose senza correzione.

La prova quantifica i residui fra visite e riusa le stesse quattro visite in ogni campo. Rimangono aperti la conservazione del flusso reale, il fondo assoluto e il confronto con PixInsight.

Riproduzione con `OPENBLAS_NUM_THREADS=1` e `python -I -S -B misura.py ARCHIVIO_ORIONE ARCHIVIO_CIGNO TRASFERIMENTO_ORIONE TRASFERIMENTO_CIGNO MOTORE_HUBER RUNTIME_ASTROPY OUTPUT.json`. Le repliche hanno prodotto lo stesso JSON.