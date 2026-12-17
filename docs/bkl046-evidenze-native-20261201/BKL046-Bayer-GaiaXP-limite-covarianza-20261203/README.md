# BKL-046 · Incertezza spettrale Gaia XP nel confronto cromatico Bayer

Il replay riproduce esattamente il confronto ottico archiviato. Sulle stelle escluse dalla stima propaga gli errori marginali Gaia XP a B−R attraverso il Jacobiano dei due integrali. Confronta la stima diagonale, una correlazione di ugual segno e un limite superiore lineare valido per qualunque covarianza positiva semidefinita con le marginali date. Il limite è la somma dei moduli dei contributi Jacobiano × sigma. Le due perturbazioni allineate con il segno del gradiente verificano che il calcolo non lineare produca variazioni simili nelle direzioni provate.

| Campo e profilo | Stelle di verifica | P90 sigma diagonale | P90 del limite superiore di sigma | P90 dei residui bilineari, A / B |
| --- | ---: | ---: | ---: | ---: |
| IC 1805, Canon di serie | 9 | 0,0039 mag | 0,0155 mag | 0,074 / 0,074 mag |
| M8–M20, Sony UV/IR + L-Pro | 19 | 0,0075 mag | 0,0282 mag | 0,126 / 0,122 mag |
| M8–M20, Siril IMX571 + L-Pro | 19 | 0,0080 mag | 0,0300 mag | 0,103 / 0,111 mag |

Gli zeri cromatici rimangono fissati alla calibrazione A. I numeri di stelle con residui superiori a tre volte il limite per sorgente sono descrittivi. Non rappresentano un test di significatività. Il limite riguarda la sola componente spettrale riportata nel VOTable. Non include la covarianza tra stelle, l’incertezza sullo zero, l’errore della risposta ottica o quello della fotometria. I risultati aiutano a distinguere questi contributi residui. La calibrazione assoluta resta aperta.

Per riprodurre usare Python 3.12. Passare a verifica.py una cartella di uscita vuota, la radice O: dei rapporti, i pacchetti Python e l’archivio filters.xspd già installato. Lo script legge l’archivio ottico e non avvia PixInsight.
