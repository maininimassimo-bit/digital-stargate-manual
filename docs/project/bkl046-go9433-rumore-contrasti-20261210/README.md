# BKL-046 | Dispersione per scala spaziale sulle pose lunghe

I sei contrasti usano gli stessi 2.538 blocchi completi 4 × 4
e gli stessi 181 blocchi completi 8 × 8. Le somme senza alternanza
riproducono v489. La tabella usa la MAD gaussiana dopo propagazione
dei pesi firmati per pixel fisico riutilizzato.

| Ricampionamento | Blocco | Somma | Sinistra − destra | Alto − basso | Righe alternate | Colonne alternate | Scacchiera |
|---|---:|---:|---:|---:|---:|---:|---:|
| Bilineare | 4 × 4 | 1,845 | 1,327 | 1,236 | 1,175 | 1,184 | 1,136 |
| Bilineare | 8 × 8 | 2,631 | 1,671 | 1,682 | 1,239 | 1,126 | 1,139 |
| Vicino più prossimo | 4 × 4 | 1,836 | 1,302 | 1,236 | 1,155 | 1,114 | 1,102 |
| Vicino più prossimo | 8 × 8 | 2,874 | 1,613 | 1,672 | 1,284 | 1,343 | 1,327 |

Il residuo cresce in modo molto più marcato nelle somme e nelle
differenze fra metà dei blocchi. Sull'8 × 8 bilineare, la deviazione
prevista con il riuso dei pixel è 1,457 volte quella diagonale per
la somma e 0,459 volte per la scacchiera. Ignorare la covarianza ha
quindi effetti opposti sulle due misure. Le sonde indicano una
componente spazialmente coerente su questa coppia di immagini,
con origine ancora da determinare. Entrambe le copie fisiche
producono lo stesso risultato. L'asse rimane aperto.
