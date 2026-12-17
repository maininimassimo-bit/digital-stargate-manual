# BKL-046 | Protezione VPHAS+ nella correzione differenziale di M20

Il confronto combina i piani per visita a somma zero con maschere definite da un riferimento VPHAS+ indipendente. Le due graduatorie usano NB659 e il residuo NB659 dopo la stima del continuo con r. Il protocollo precedente qualifica 124 delle 154 celle del campo. Si escludono dalla sola stima le 24 celle più alte di ciascuna graduatoria oppure, come controllo, le 24 più basse. I settori di verifica mantengono tutte le celle. Il programma riproduce byte per byte sia il rapporto VPHAS+ sia quello del modello differenziale robusto.

Il criterio congiunto richiede di trattenere almeno il 90% del segnale nella visita iniettata, trasferirne al massimo il 5% in ciascuna delle altre e limitare al 10% l'aumento del P90 rispetto al fit congiunto ai minimi quadrati senza maschera.

| Fit Huber a una scala robusta | Peggior aumento del P90 | Minimo segnale trattenuto | Massimo trasferimento | Iniezioni entro le soglie di flusso |
| --- | ---: | ---: | ---: | ---: |
| Senza maschera | 7,16% | 89,81% | 3,60% | 6/8 |
| Esclusione delle celle alte, NB659 | 5,66% | 88,22% | 4,07% | 4/8 |
| Esclusione delle celle basse, NB659 | 27,32% | 89,40% | 3,80% | 7/8 |
| Esclusione delle celle alte, residuo di continuo | 16,22% | 91,18% | 3,22% | 8/8 |
| Esclusione delle celle basse, residuo di continuo | 23,94% | 88,11% | 4,17% | 5/8 |

Nessuna delle dieci combinazioni, comprese quelle ai minimi quadrati, rispetta entrambi i criteri. L'esclusione delle celle con residuo di continuo più alto protegge tutte le iniezioni individuali con Huber, ma peggiora troppo la previsione del fondo sui settori esclusi. Le prove con segnale comune conservano la risposta e tutti i fit rispettano il vincolo di somma zero.

Le configurazioni riusano quattro visite e due posizioni sintetiche. Restano aperti il comportamento su segnali osservati, la risposta assoluta e il confronto con PixInsight.

Riproduzione con `OPENBLAS_NUM_THREADS=1` e `python -I -S -B misura.py RADICE_H RADICE_PACCHETTI RUNTIME_ASTROPY OUTPUT.json`. Le repliche hanno prodotto lo stesso JSON.