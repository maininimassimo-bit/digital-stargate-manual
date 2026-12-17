# BKL-046 | Replica del rumore GO9433 con due pose da 340 s

La registrazione a 500 px si è fermata con 17 e 13 controlli per la stima,
a fronte dei 20 richiesti. A 850 px sono rimasti 57 e 54 inlier e il p90
locale sui controlli esclusi è risultato 0,17 e 0,15 px. I due riscontri
sono stati riprodotti su entrambe le copie fisiche degli ingressi.

| Blocchi bilineari | N, 340 s | MAD con ERR diagonale | MAD con riuso dei pixel | Fattore previsto per 340 s | Fattore previsto per 10 s |
|---|---:|---:|---:|---:|---:|
| 1 × 1 | 71.972 | 1,364 | 1,364 | 1,000 | 1,000 |
| 1 × 4 | 14.530 | 1,782 | 1,515 | 1,183 | 1,176 |
| 4 × 1 | 14.739 | 1,838 | 1,551 | 1,200 | 1,200 |
| 2 × 2 | 15.365 | 1,936 | 1,538 | 1,270 | 1,269 |
| 4 × 4 | 2.538 | 2,535 | 1,845 | 1,401 | 1,399 |
| 8 × 8 | 181 | 3,872 | 2,631 | 1,457 | 1,460 |

Il fattore previsto è simile tra le due coppie, sullo stesso cielo e con la
stessa A8. Nelle pose lunghe rimane un eccesso ampio anche con il vicino
più prossimo, che dà una MAD corretta di 1,836 a 4 × 4 e 2,874 a 8 × 8.
La sola propagazione del riuso dei pixel non basta a descrivere questi
residui. Supporto DQ, segnale astronomico residuo, errore di registrazione
e struttura del fondo possono contribuire e restano da isolare.
