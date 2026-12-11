# BKL-046 | Correzione CTE e rumore nelle pose lunghe

Il controllo confronta FLT e FLC delle stesse due esposizioni
GO9433 da 340 s, sul supporto comune dopo il filtro DQ. Le 50
griglie inverse hanno gli stessi indici e pesi di campionamento
nei due prodotti. Entrambe le copie fisiche riproducono il
riscontro v489 e danno lo stesso esito del confronto appaiato.

| Ricampionamento e somma | N | MAD FLT | MAD FLC | MAD del cambiamento in sigma FLT |
|---|---:|---:|---:|---:|
| Bilineare 4 × 4 | 2.476 | 1,852 | 1,849 | 0,035 |
| Bilineare 8 × 8 | 167 | 2,590 | 2,625 | 0,050 |
| Vicino più prossimo 4 × 4 | 2.476 | 1,839 | 1,839 | 0,036 |
| Vicino più prossimo 8 × 8 | 167 | 2,845 | 2,819 | 0,051 |

Il rapporto mediano fra le deviazioni previste da ERR è circa
1,000002 per le somme e per i contrasti a scacchiera. Lo scarto
osservato è presente in entrambi i prodotti. Su questo supporto
la differenza di prodotto è troppo piccola per spiegare lo
scarto residuo. Il risultato riguarda i campioni validi in
entrambe le versioni e non attribuisce l'origine fisica dello
scarto né chiude la validazione.
