# BKL-046 — Attribuzione dei rigetti DQ in NGC 6440

La verifica distingue i flag DQ dagli errori numerici nei primi tre controlli che richiedono pixel validi, ossia ricerca del picco, centratura e apertura intera. Nei quattro FITS riservati tutti i rigetti a questi stadi sono attribuibili a flag DQ, senza campioni non finiti o errori non positivi nei pixel esaminati. Il calcolo riproduce i conteggi della diagnostica precedente.

| Esposizione | Rigetti DQ nei tre stadi | Sorgenti respinte con flag 16 | Con flag 32 | Con flag 1024 | Con flag 4096 |
| --- | ---: | ---: | ---: | ---: | ---: |
| icaj07ocq | 231 | 134 | 58 | 42 | 46 |
| icaj08xwq | 242 | 152 | 64 | 41 | 39 |
| icaj12j0q | 245 | 163 | 38 | 56 | 48 |
| icaj13u1q | 254 | 175 | 38 | 38 | 64 |

Per UVIS il manuale STScI associa questi valori a pixel caldi, pixel instabili, trappole di carica e raggi cosmici rilevati da AstroDrizzle. Una sorgente può comparire in più colonne. Le esclusioni successive degli stamp frazionari e il supporto dell'anello di fondo sono fuori da questa attribuzione. [Tabella UVIS DQ di STScI](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps)

Il flag dei pixel caldi è il più frequente a questi stadi in tutte e quattro le pose. Il prossimo campione può essere selezionato misurando la copertura con le maschere DQ effettive prima di stimare gli intervalli. I criteri fotometrici congelati restano applicati integralmente. Due esecuzioni hanno prodotto lo stesso JSON. Nessuna prova PixInsight è stata eseguita.
