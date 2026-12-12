# BKL-046 · N11B · Fase Drizzle e copertura dei pixel di uscita

Il controllo usa le due pose F660N già fissate, il raggio 0,25″, la scala 0,025″ per pixel e le fasi 0 e 0,5. Confronta pixfrac 0,7 e 1, con fondo, DQ e spostamento del centro identici entro ciascun caso. I pixel della griglia fissa e di quella traslata sono intersecati nelle stesse coordinate fisiche. L'area di ogni intersezione dentro l'apertura viene integrata analiticamente. Le somme di riga e colonna recuperano le due aperture distinte e la somma delle differenze riproduce il risultato fotometrico. [Sovrapposizione dei pixel in Drizzle](https://hst-docs.stsci.edu/drizzpac/chapter-3-description-of-the-drizzle-algorithm/3-2-drizzle-concept)

| Configurazione | j8dj01xgq, fase 0 / 0,5 | j8dj01xiq, fase 0 / 0,5 |
| --- | ---: | ---: |
| pixfrac 0,7 | −4,148 / +3,822 pp | −4,050 / +3,843 pp |
| pixfrac 1,0 | +0,006 / +0,006 pp | −0,006 / +0,008 pp |

A pixfrac 0,7, le intersezioni in cui almeno una griglia ha peso inferiore alla metà del proprio massimo locale rappresentano l'80,0–80,8% dell'area e raccolgono quasi tutta la variazione netta. Le due griglie hanno supporto positivo e nessuna intersezione utilizzata scende sotto il 5% del massimo locale. Il nucleo entro 0,10″ contribuisce al 64,6–68,3% della variazione netta. Il primo decile delle intersezioni per contributo assoluto raccoglie il 78,1–80,9% della somma assoluta. I pesi qui descrivono la copertura calcolata dal motore, senza imporre un nuovo taglio.

A pixfrac 1 il residuo netto è al massimo 0,00764 pp. Le differenze locali si compensano nell'apertura. I due casi di pixfrac servono come confronto appaiato per la prova nativa con stessa griglia, supporto e centro. Le due repliche producono lo stesso SHA-256. La prova riguarda le due pose selezionate e il motore Drizzle offline. La risposta di PixInsight resta da misurare dopo ammissione R4.