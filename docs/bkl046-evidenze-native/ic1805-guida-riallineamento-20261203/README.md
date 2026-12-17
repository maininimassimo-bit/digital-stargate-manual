# BKL-046 · Riallineamento locale della guida indipendente IC1805

Il replay dei FITS IGAPS e delle mappe di confidenza riproduce esattamente tutte le 96 misure di base. Per ciascun caso il fit aggiuntivo sceglie fra 49 traslazioni fino a ±0,75 campioni ridotti per asse. Guadagno, offset e traslazione sono stimati solo sui pixel integri del gruppo di addestramento. Gli errori della guida sono valutati su pixel integri separati vicino al bordo. L'errore nel troncamento è misurato a posteriori sul riferimento prima del limite digitale. [Prova di origine](../bkl046-ic1805-independent-extended-clip/README.md)

| Spostamento orizzontale imposto | Errore guida ridotto sul gruppo separato | Raccordo migliore del corrispondente raccordo WCS in entrambi gli errori | Raccordo migliore del troncato in entrambi gli errori, WCS → riallineato |
| --- | ---: | ---: | ---: |
| 0 | 27 su 32 | 22 su 32 | 7 → 5 |
| 0,25 | 25 su 32 | 20 su 32 | 6 → 5 |
| 0,75 | 29 su 32 | 28 su 32 | 1 → 4 |

In tutto l'errore della guida si riduce in 81 su 96 casi, mentre il raccordo riallineato migliora sul troncato in 14 su 96, lo stesso conteggio del raccordo fisso. I 96 confronti ripetono regioni, epoche, livelli e spostamenti. La prova non separa riallineamento, ricampionamento e differenze fra PSF. Non autorizza una soglia di produzione.

Per riprodurre usare verifica.py con il codice e il rapporto congelati delle pose distinte, il mosaico v2, le dipendenze, le pose e le mappe di confidenza già fissate, e un nuovo output. Due esecuzioni hanno prodotto byte identici. Nessuna esecuzione PixInsight.
