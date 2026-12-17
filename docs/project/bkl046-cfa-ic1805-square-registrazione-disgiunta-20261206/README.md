# IC 1805, sensibilità Square dopo la rimisura dei centroidi RAW

Il controllo usa 38 luci CR2 e 17 dark verificati e conserva la ripartizione disgiunta delle stelle di IC 1805. Il primo confronto (riscontro.json) mostra che le posizioni archiviate sono quasi esattamente riproducibili con un'affine, fino a 0,00269 pixel sugli scarti massimi. L'esito riguarda le posizioni del rapporto precedente e non misura l'errore dei centroidi osservati.

Per un confronto su posizioni misurate nuovamente si stimano i centroidi sui campioni verdi del RAW sottratto del dark. Si usano una corona separata per il fondo, un'apertura fissa per il centro, soglie di segnale dichiarate e un vincolo di prossimità alla posizione iniziale. Si stima l'affine con almeno 12 stelle della coorte di calibrazione. La fotometria appaiata usa solo le stelle della coorte di verifica con supporto comune fra centri misurati e predetti e fra pixfrac 0,7 e 1,0.

Dieci delle 38 pose qualificano il fit, con 82 associazioni stellari di verifica. I centroidi scartati mancano del segnale minimo di picco o di apertura. Nelle pose ammesse il residuo mediano per posa va da 0,081 a 0,158 pixel nativi, con massimo 0,437 pixel.

| Canale | Stelle comparabili | Variazione massima del confronto | Inversioni di segno |
| --- | ---: | ---: | ---: |
| R | 2 | 0,068 punti percentuali | 0 |
| G | 13 | 1,177 punti percentuali | 4 |
| B | 2 | 0,023 punti percentuali | 0 |

Il verde mostra sensibilità alla scelta della registrazione sui dati misurati. La scarsità di supporto utile in R e B impedisce una verifica comparabile con M42 per quei canali. I centroidi in apertura sono misure locali condizionate alla selezione e alle posizioni iniziali. Le osservazioni condividono pose e stelle. Nessuna qualifica fotometrica fisica o nativa deriva dal test.
