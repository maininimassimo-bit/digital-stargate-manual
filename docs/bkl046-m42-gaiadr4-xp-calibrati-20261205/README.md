# M42 — calibrazione offline dei 44 spettri Gaia DR4 XP

GaiaXPy 3.0.0 ha calibrato i 44 record usando i coefficienti, le correlazioni e le deviazioni standard BP/RP originali. Le deviazioni standard sono state rilette dai Parquet fissati e associate allo stesso identificativo della sorgente e della soluzione.

Ogni spettro ha 343 campioni da 336 a 1020 nm con passo di 2 nm. Il risultato include incertezze e 58.653 termini di correlazione per spettro. I due archivi numerici salvati su H coincidono byte per byte. Il calcolo è stato eseguito senza accesso di rete.

Per stimare i flussi attesi nelle bande Canon occorre applicare una curva di risposta verificata per l'intera catena ottica. Gli spettri campionati non costituiscono ancora una calibrazione fotometrica della camera. [Calibrazione ESA Gaia DR4 BP/RP](https://arxiv.org/abs/2612.03817) · [GaiaXPy 3.0.0](https://pypi.org/project/GaiaXPy/3.0.0/)
