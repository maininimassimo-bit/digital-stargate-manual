# BKL-046 | Controllo fuori campione del gradiente di fondo

Per ciascuna delle 25 regioni sulle due pose HST da 340 s, il fondo
costante e quello piano sono stati stimati sullo stesso gruppo di
blocchi e valutati sui pixel dell'altro gruppo. Tutte le 50
partizioni per ricampionamento erano utilizzabili. L'inversione dei
gruppi copre una volta sola ciascun blocco completo.

| Ricampionamento | Blocco | N | MAD con fondo costante | MAD con fondo piano |
|---|---:|---:|---:|---:|
| Bilineare | 4 × 4 | 2.538 | 2,020 | 2,078 |
| Bilineare | 8 × 8 | 181 | 2,998 | 2,785 |
| Vicino più prossimo | 4 × 4 | 2.538 | 2,033 | 2,104 |
| Vicino più prossimo | 8 × 8 | 181 | 3,140 | 2,777 |

Le MAD sono normalizzate con ERR e con il riuso dei pixel. Il piano
riduce la MAD aggregata sui blocchi più grandi e la aumenta sui blocchi
4 × 4. Rimane uno scarto ampio. I due modelli usano qui una stima del
fondo fuori campione, mentre v489 sottraeva la mediana dell'intera
regione. I due risultati vanno dunque letti come prove con procedure
diverse. Le copie fisiche H e K producono lo stesso riscontro e
riproducono byte per byte il controllo v489.
