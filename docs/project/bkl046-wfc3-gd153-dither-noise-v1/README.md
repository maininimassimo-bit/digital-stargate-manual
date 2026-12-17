# BKL-046 · Diagnostica dell’incertezza fotometrica nei dither di GD153

Ho riletto SCI, ERR e DQ dei dodici FITS delle quattro terne già ammesse su UVIS1. Con la stessa mappa di area, gli stessi centri, la mediana del fondo fra 16 e 22 pixel e i raggi 5 e 10 pixel, tutti i flussi d’apertura coincidono esattamente con il rapporto archiviato. [Misure e confronto di riferimento](../bkl046-wfc3-gd153-epoch-compare-uvis1-v1/README.md)

Ho propagato il piano ERR supponendo indipendenza fra pixel e tra esposizioni. Due varianti aggiungono l’incertezza del fondo, una dalla dispersione robusta del campione nell’anello e una dalla variazione della mediana escludendo a turno otto settori angolari. Per la variazione cromatica fra i due raggi ho conservato la covarianza dovuta ai pixel in comune e al fondo condiviso.

| Stima sui colori a 5 e 10 pixel | Intervallo sulle singole terne |
| --- | ---: |
| Solo ERR diagonale | 5,98–7,27 mmag |
| ERR e fondo, dispersione robusta | 6,08–7,28 mmag |
| ERR e fondo, esclusione per settore | 5,99–7,27 mmag |

Con la stima per settore, lo scarto massimo tra dither è 21,11 mmag a 5 pixel, a fronte di 10,21 mmag combinati, e 18,13 mmag a 10 pixel, a fronte di 10,05 mmag. Entrambi riguardano F438W − F814W nella visita iaah12. Nessuno dei dodici scarti supera tre volte la stima combinata. Per la variazione cromatica da 5 a 10 pixel, la stima per settore è di 1,86–2,32 mmag, includendo la covarianza fra aperture.

Le stime riguardano il rumore dei pixel e il fondo nelle pose ammesse. Mancano la covarianza spaziale completa, l’incertezza dell’energia racchiusa, la calibrazione del flat e il confronto su un campione di più stelle. Il rapporto non tratta i multipli della stima come significatività statistica. L’asse FILTER_COLOR/2 resta aperto. La replica è identica. [Protocollo](protocollo.json) · [Esiti per posa e dither](riscontro.json)
