# BKL-046 · Sensibilità della registrazione alle stelle di calibrazione

I centroidi provengono dalle coorti fissate di M42 e IC 1805. Su M42 sono confrontate 15 pose rispetto alla posa di riferimento, con 20 stelle di calibrazione e 24 stelle di verifica per posa. Su IC 1805 la misura dei centroidi verdi sui RAW ammette 10 pose su 38, con 12–16 stelle di calibrazione e 82 associazioni stella-posa di verifica. Le stelle di verifica restano fuori da tutte le stime. I risultati fotometrici precedenti di IC 1805 sono riprodotti esattamente nella stessa elaborazione.

| Campo | Pose in cui l'affine riduce la mediana rispetto alla similitudine | Massimo spostamento omettendo una stella | Massimo spostamento usando solo una metà spaziale |
| --- | ---: | ---: | ---: |
| M42 | 14/15 | 0,26 px | 1,72 px |
| IC 1805 | 7/10 | 0,20 px | 2,22 px |

Gli spostamenti confrontano la posizione predetta con quella del modello affine calibrato sulla coorte completa. Le metà spaziali sono divise per mediana su X e su Y e possono richiedere estrapolazione. La mediana dei residui dell'affine sulle stelle fuori fit varia fra 0,164 e 0,367 px per M42 e fra 0,081 e 0,158 px per IC 1805. L'affine migliora la mediana rispetto alla sola traslazione in 15/15 e 9/10 pose. Tutte le 100 stime con metà spaziale hanno superato la verifica di rango e condizionamento.

Le repliche dei due report per posa hanno SHA-256 identico. Il test esamina la stabilità geometrica dei centri. Gli spostamenti delle metà spaziali non sono stati propagati a un ricampionamento completo o interpretati come errori fotometrici. La validazione richiede ancora misure indipendenti e la verifica nel processo nativo.
