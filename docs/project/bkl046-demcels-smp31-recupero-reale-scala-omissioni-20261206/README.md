# BKL-046 · Calibrazione SMP31 con omissione di una stella

Il controllo ricalcola sui FITS reali le otto scale stellari fra la posa di riferimento da 590,7 s e le pose sature. Le scale e i residui sulle stelle di verifica coincidono con quelli archiviati. Per le scale template da 30 s si riusano i rapporti archiviati sulle stelle di calibrazione. A ogni refit si omette la stessa identità da entrambe le coorti, se presente, e si ricalcolano le mediane sulle altre stelle. Restano fissi i pixel misurati, il supporto geometrico e le PSF.

| Raggio | Entro il 5% alla scala nominale | Entro il 5% per ogni omissione ammessa | Massima variazione dal nominale |
| --- | ---: | ---: | ---: |
| 1,5 arcsec | 0/17 | 0/16 | 2,59 punti percentuali |
| 2,5 arcsec | 14/17 | 13/16 | 2,35 punti percentuali |
| 3,5 arcsec | 15/17 | 12/16 | 2,24 punti percentuali |

Un abbinamento ha soltanto tre stelle per entrambe le stime. Nessuna sua omissione mantiene il minimo di tre stelle e il report conserva il caso come non valutabile. A 2,5 arcsec, per EXPNUM 809850 due template restano sempre oltre il 5%. Il terzo attraversa la soglia.

Le due repliche hanno impronte identiche. Il controllo misura l'influenza di una singola stella sulla stima d'insieme. Restano aperte la linearità della risposta e le componenti di incertezza fra esposizioni che non sono rappresentate dalle omissioni.
