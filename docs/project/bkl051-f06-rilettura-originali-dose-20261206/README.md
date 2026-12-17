# BKL-051 F06 · Rilettura degli originali XISF per i contrasti di dose

Il controllo ricollega il calcolo di dose, tempo e covarianza ai 32 originali dichiarati. Rilegge le impronte del file e dell'header, controlla il ruolo flat o dark, lo strumento, binning, guadagno, offset, temperatura e durata. Richiede un'immagine UInt16 a un canale, con blocco pixel non compresso coerente con la geometria dichiarata e la lunghezza effettiva. L'inventario distingue il ruolo di tutti i frame e le identità vengono rilette al termine.

Due repliche con 24 flat e 8 dark in formato XISF sintetico hanno SHA-256 identico. Il collaudo respinge un ruolo errato, un percorso fuori radice, l'header discordante e un byte alterato nel blocco pixel.

La rilettura lega le dichiarazioni ai byte conservati. Il calcolo della covarianza dai pixel, l'autenticazione del registro sulla strumentazione fisica e il collegamento certificato fra orologio ed esposizione richiedono ulteriori evidenze. Il controllo non richiede ammissione R4 e non modifica il piano.
