# BKL-046 — Bias e flat nel residuo spaziale ZTF

Il banco rilegge le otto coppie di bias e flat archiviate e riproduce esattamente il precedente rapporto sulle differenze globali fra notti. Il nuovo confronto sottrae la mediana da ogni mappa di differenza appaiata fra notti. Usa le stesse celle di cielo da 64 pixel, gli stessi pixel ammessi e la stessa calibrazione comune alternativa per ciascuna coppia di notti.

| Campo | Celle comuni | Confronti fra notti | P90 originale centrato, DN | Massimo rapporto fra P90 del cambiamento e P90 originale | Minima correlazione spaziale prima/dopo |
| --- | ---: | ---: | ---: | ---: | ---: |
| M20 | 60 | 3 | 0,642–1,048 | 33,75% | 0,9704 |
| Orion | 1188 | 3 | 5,191–15,996 | 34,71% | 0,9692 |

Il rapporto guarda al P90 assoluto del cambiamento della mappa centrata. Non misura la quota di varianza spiegata dalla calibrazione. La sostituzione di bias e flat incide poco sulle grandi differenze globali documentate in precedenza, ma può spostare la mappa centrata di circa un terzo del P90 di riferimento. Le correlazioni prima/dopo restano elevate. Il criterio scientifico conserva gli effetti globali e spaziali come esiti distinti.

Il test ricalcola soltanto una sostituzione lineare dello stadio ad alta frequenza. Le coppie riusano le stesse notti. Rimangono fuori la pipeline completa, la dose ottica indipendente, starflat, linearità e prova nativa. Nessuna chiusura scientifica.

Per riprodurre da DSG-Shared, eseguire misura.py con Python 3.12 e il percorso di uscita. Il programma richiama il banco congelato, rilegge gli ingressi verificati su H: e confronta l'intero rapporto originario prima di derivare le nuove statistiche. Due esecuzioni hanno prodotto gli stessi byte. [Rapporto originario](../bkl046-ztf-joint-bias-flat-screen-20261207/riscontro.json)
