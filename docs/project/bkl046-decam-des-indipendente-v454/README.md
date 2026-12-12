# BKL-046 — Controllo fotometrico DES DR2 su NGC1365

La fotometria DES DR2 è stata usata per valutare la correzione DECam a due bande senza impiegarla nella stima degli offset. DES DR2 ancora la sua calibrazione assoluta al riferimento spettrofotometrico HST CALSPEC C26202. Le sei esposizioni DECam valutate sono del 5, 8 e 29 gennaio 2023, successive alla pubblicazione DES DR2 del 2021. L'astrometria Gaia è usata per identificare le stesse stelle. Il confronto condivide lo strumento DECam e non presuppone che le risposte atmosferiche dei due insiemi coincidano. [Pubblicazione DES DR2](https://arxiv.org/abs/2101.05765) · [Catalogo DES su NOIRLab](https://datalab.noirlab.edu/data/dark-energy-survey)

Sono state richieste le 122 identità fissate in v405. Il catalogo ha restituito 122 corrispondenze, di cui 116 superano i criteri di qualità e 41 appartengono anche al campione Gaia XP v436. I quattro CCD contribuiscono rispettivamente con 5, 10, 10 e 16 stelle. Per ogni notte gli offset sono quelli stimati sui tre CCD donatori con SkyMapper trasferito al sistema DECam e le curve v451. DES interviene solo nel calcolo dei residui sul quarto CCD.

| RMS rispetto a DES DR2 | Dati grezzi (mag) | Correzione storica in g (mag) | Correzione a due bande (mag) |
| --- | ---: | ---: | ---: |
| g | 0,792–1,079 | 0,239–0,289 | 0,010–0,035 |
| r | 0,114–0,151 | 0,114–0,151 | 0,005–0,034 |
| g−r | 0,910–1,194 | 0,358–0,422 | 0,009–0,034 |

La correzione a due bande migliora tutte e tre le metriche in 12/12 verifiche, sia rispetto alle misure grezze sia rispetto alla correzione storica. L'esito vale anche nelle quattro perturbazioni della traccia SkyMapper DR4. Le tre notti ripetono le stesse 41 stelle. Il riscontro indipendente da Gaia XP riguarda la fotometria di riferimento di questo campo e resta distinto dalla qualifica assoluta generale, che richiede altri campi e il controllo delle risposte effettive. La replica è identica. Nessuna prova nativa è partita in questo incremento.

