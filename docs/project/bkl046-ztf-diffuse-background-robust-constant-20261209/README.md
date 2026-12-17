# BKL-046 | Offset robusto a somma zero per segnali diffusi deboli

La prova riproduce byte per byte il controllo precedente con un solo offset per visita ai minimi quadrati. Usa gli stessi campioni a supporto comune, sei differenze, quattro settori esclusi a turno e due sagome a 1 e 2 DN nei campi M20, Orione e Cigno. Le due alternative stimano i soli offset con Huber a 1 e 0,75 scale robuste. Si ricalcolano gli offset dopo ogni iniezione mantenendo il vincolo di somma zero.

| Campo | Scala di Huber | Massimo aumento del P90 rispetto all'offset ordinario | Minimo trattenuto a 1 DN | Minimo trattenuto a 2 DN |
| --- | ---: | ---: | ---: | ---: |
| M20 | 1 | 4,79% | 83,83% | 86,94% |
| M20 | 0,75 | 5,28% | 83,08% | 86,79% |
| Orione | 1 | 20,61% | 93,98% | 94,10% |
| Orione | 0,75 | 22,11% | 95,60% | 95,22% |
| Cigno | 1 | 13,90% | 91,00% | 91,69% |
| Cigno | 0,75 | 16,92% | 90,53% | 91,62% |

Nessuna variante rispetta congiuntamente le soglie del 90% di conservazione, del 5% di trasferimento spurio per visita e del 10% di massimo aumento del P90 rispetto all'offset ordinario. Orione e Cigno superano le soglie di conservazione e trasferimento in tutte le iniezioni, ma non il limite sul fondo. Su M20 il limite sul fondo passa e la conservazione minima resta sotto soglia. Il vincolo di somma zero tiene in tutte le prove.

La prova riguarda tre campi, con quattro visite riusate per campo e sagome sintetiche. Restano aperti la risposta al segnale reale, il fondo assoluto e il confronto con PixInsight.

Riproduzione con `OPENBLAS_NUM_THREADS=1` e `python -I -S -B misura.py RADICE_H RADICE_PACCHETTI RUNTIME_ASTROPY OUTPUT.json`. Le repliche hanno prodotto lo stesso JSON.