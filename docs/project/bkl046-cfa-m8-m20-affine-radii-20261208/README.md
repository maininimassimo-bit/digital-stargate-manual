# BKL-046 · Sensibilità al raggio del confronto CFA M8–M20

Il banco rilegge 14 pose RGGB calibrate e riproduce il risultato di riferimento a raggio 6. Misura raggi 4, 6 e 8 pixel nativi, con annulus di fondo affine 9–12, due calibrazioni, tre combinazioni mappa–centro e scala d'uscita invariata. In ogni canale mantiene le stesse stelle con supporto sufficiente e flusso positivo in tutte le combinazioni. Il confronto usa il P90 della differenza relativa di flusso fra metà temporali.

| Canale | Stelle comuni | CFA diretto con P90 minore, raggio 4 | Raggio 6 | Raggio 8 |
| --- | ---: | ---: | ---: | ---: |
| R | 38 | 6/6 | 6/6 | 6/6 |
| G | 53 | 0/6 | 6/6 | 6/6 |
| B | 38 | 0/6 | 2/6 | 0/6 |

Nel verde, il P90 del debayer meno quello del CFA diretto passa da −0,322–−0,206 punti percentuali a raggio 4 a +0,094–+0,171 a raggio 6. Omettere una singola stella non inverte il segno in queste configurazioni. In blu, le due configurazioni favorevoli al CFA diretto a raggio 6 cambiano segno in almeno un controllo di omissione. Cambiare il solo raggio può quindi modificare la preferenza nel campione.

La precedente prova IC 1805 osservava un'inversione fra 6 e 8 nel verde e nel blu. In M8–M20 l'inversione sistematica del verde avviene fra 4 e 6. I dati dei due campi hanno sequenze e supporto diversi. L'omissione di una stella misura la sensibilità sul campione. Le configurazioni riusano le stesse pose e non forniscono repliche osservative indipendenti. Restano aperti il confronto nativo a scala comune e la calibrazione del flusso assoluto.

Su DSG-Shared impostare OPENBLAS_NUM_THREADS=1 ed eseguire misura.py con la cartella BKL046-CFA-M8-M20-Affine-Ordine-Fotometria-20261207, la cartella BKL046-CFA-M8-M20-Debayer-Ordine-Reale-20261207, il file BKL046-CFA-M8-M20-mosaici-calibrati-v2.zip e un percorso di uscita assente. Gli ingressi sono vincolati per impronta. Due esecuzioni hanno prodotto byte identici. Nessuna prova PixInsight o chiusura scientifica.