# BKL-046 · SMP31 · Dispersione tra pose brevi e residuo condiviso

Ciascuna ricostruzione delle pose realmente sature mantiene la stessa
calibrazione, PSF e immagine di riferimento del confronto precedente.
All'interno della stessa posa lunga si confrontano le ricostruzioni
ottenute da pose brevi distinte, sull'intersezione dei pixel validi.
Si riproducono le 51 misure integrate pubblicate. Sette pose lunghe
hanno almeno due template ammessi, con 11 confronti a coppie. Per
l'ottava posa la dispersione tra template resta indeterminata.

Per ciascun pixel, il residuo quadratico medio rispetto al riferimento
da 590,7106 s si scompone nel quadrato del residuo medio tra template
e nella dispersione attorno a quella media. Il controllo verifica
anche che la dispersione corrisponda alla media dei quadrati delle
differenze dirette tra coppie.

| Apertura | Quota condivisa del residuo quadratico, min–max sulle sette pose | Somma delle differenze assolute tra template, min–max |
| --- | ---: | ---: |
| 1,5″ | 95,14–98,57% | 1,85–3,55% |
| 2,5″ | 95,37–98,73% | 1,63–3,47% |
| 3,5″ | 95,44–98,79% | 1,54–3,30% |

Le differenze assolute tra template sono espresse sul flusso di
riferimento. La quota condivisa descrive gli scarti rispetto alla
stessa posa da 590,7106 s. Gli scarti comuni possono includere
contributi della lunga satura, del riferimento, del ricampionamento, della
PSF e della calibrazione. La scomposizione non quantifica queste
fonti separatamente e non fornisce un intervallo di confidenza.

Le due esecuzioni hanno prodotto lo stesso SHA-256 per il JSON:
65bec7e46900d68f2c162e9572f9383c4ee706f37e6c46678c64b6cf3c339af9.
