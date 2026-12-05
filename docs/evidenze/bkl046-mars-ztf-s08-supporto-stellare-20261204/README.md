# BKL-046 MARS V2 · Copertura s08 del nuovo supporto stellare

Il controllo ha proiettato i centri di tutti i pixel resi validi dalle copie FITS V2 sulle 73 tessere in banda R dell'atlante s08, usando la WCS dei campi e la geometria TAN del catalogo. Ha inoltre riletto il reticolo di 16.641 punti di ciascun campo. La deviazione WCS osservata tra le copie precedenti e V2 è zero sul reticolo e tutti i pixel già validi coincidono bit per bit.

| Campo | Centri aggiunti | Centri coperti da s08 in R | Tessere che coprono individualmente il nuovo supporto |
| --- | ---: | ---: | ---: |
| Orion | 234.113 | 234.113 | 2 |
| M20 | 713.246 | 0 | 0 |

Il margine minimo dei centri aggiunti in Orion è di circa 718,5 pixel sulla meno ampia delle due tessere che superavano il controllo geometrico. La nuova maschera non cambia quindi il ruolo geometrico previsto per i due campi. La verifica riguarda i metadati dell'atlante e i centri dei pixel. Il modello MGC, il diagnostico nativo di assenza di copertura per M20 e il comportamento di PixInsight sui FITS V2 restano da osservare dopo l'ammissione R4.

Le due esecuzioni hanno prodotto lo stesso riscontro. Il banco ha riletto l'impronta dell'atlante e non ne ha decodificato le immagini. Nessuna esecuzione PixInsight o chiusura scientifica.
