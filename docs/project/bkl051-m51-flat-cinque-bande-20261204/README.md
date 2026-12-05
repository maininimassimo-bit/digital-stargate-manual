# BKL-051 — Confronto appaiato dei flat M51 nelle cinque bande

Sono stati riletti per SHA-256 e decodificati 50 flat M51 del 22 marzo, dieci per banda, in 25 coppie disgiunte. Le cinque coppie L-Pro riproducono esattamente il controllo precedente. Per ciascuna coppia si confronta la varianza grezza con quella dopo la correzione di scala stimata su metà delle tessere e valutata sull'altra metà. In 336 blocchi completi per coppia si confronta inoltre la varianza locale fra quartili della media del segnale.

| Banda | Variazione della varianza dopo correzione | Rapporto tra varianze mediane nel quartile di segnale più alto e più basso |
| --- | ---: | ---: |
| Blu | +0,006% a +0,093% | 1,112–1,117 |
| Green | −0,105% a +0,071% | 1,111–1,119 |
| Hα 7 nm | −0,042% a +0,048% | 1,110–1,119 |
| L-Pro | −0,080% a +0,036% | 1,103–1,108 |
| Red | −0,048% a +0,049% | 1,098–1,108 |

La scala globale incide poco in tutte le bande. La varianza locale è sistematicamente più alta nelle zone con segnale più alto. Le distribuzioni si riferiscono a posizioni e illuminazioni diverse sullo stesso rivelatore. Filtro, esposizione, posizione e contributi elettronici non sono separati causalmente. Il rapporto non qualifica guadagno, rumore di lettura né controlli astronomici indipendenti.

Le due esecuzioni su DSG-Shared hanno prodotto JSON identici e archiviati su K:. SHA-256 `d14c83294357c36182a09f27be9ec3b0fd9546586a419ecb23b3c2d527642ce8`. R4 invariato. Nessun avvio PixInsight o chiusura scientifica.
