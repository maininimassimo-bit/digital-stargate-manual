# BKL-046 · Ripetizione dei picchi F814W marcati DQ 4096

Il campione comprende 436 sorgenti Gaia distinte del collaudo precedente, con almeno un confronto respinto dal controllo dei centroidi delle pose da 10 s. Il test legge i pixel calibrati e confronta cinque posizioni celesti per sorgente. La posizione Gaia è accompagnata da quattro traslazioni cardinali di 1,8 arcsec. La diagnostica ignora il solo bit 4096 nel controllo numerico del supporto. Mantiene gli altri flag, la soglia SNR 15 e il limite di 1,5 pixel rispetto al centro previsto. I FITS originali sono letti senza modifiche.

| Posizione | Centroidi misurabili in almeno tre visite | Tutti i massimi misurati marcati 4096 | Escursione del segnale ≤15% |
| --- | ---: | ---: | ---: |
| Gaia | 226 | 226 | 225 |
| Est 1,8″ | 0 | 0 | 0 |
| Ovest 1,8″ | 0 | 0 | 0 |
| Nord 1,8″ | 1 | 0 | 1 |
| Sud 1,8″ | 0 | 0 | 0 |

Tra le 226 sorgenti, 150 ricompaiono in tre visite e 76 in quattro. L'escursione è la differenza fra massimo e minimo divisa per la mediana del segnale, dopo correzione PAM e sottrazione del fondo, in un'apertura diagnostica da 3 pixel. I risultati mostrano che la maschera d'archivio intercetta picchi ripetuti nelle posizioni Gaia, con una sola ripetizione sui controlli spostati. I campioni derivano da una selezione precedente sui rifiuti. I conteggi dei controlli non stimano un tasso di falsi positivi per l'intero campo.

Il replay riproduce il rapporto byte per byte. Questa verifica riguarda la natura dei picchi e non promuove il recupero fotometrico in apertura da 12 pixel. Il ricalcolo AstroDrizzle resta una verifica separata.
