# BKL-046 · Calibrazione su notti distinte del campo bersaglio

Per ogni coppia si confrontano la scala unitaria, la scala stimata sull'altro campo e la scala stimata sulle altre coppie dello stesso campo. Tutte le notti di verifica restano fuori da entrambe le stime. M20 dispone di quattro coppie di calibrazione per verifica, Orione di una sola. Le due griglie, i pesi e gli stimatori riusano le stesse esposizioni.

Per M20 con il fit sui pixel originali, la calibrazione interna migliora quattro coppie su cinque contro la scala unitaria su entrambe le griglie. L'errore mediano assoluto di log-scala scende da 0,119 e 0,117 a 0,056 e 0,041. A Orione lo stesso metodo aumenta l'errore mediano su entrambe le griglie. Con pile GLS e pesi inversi alla varianza degli ingressi, la calibrazione locale migliora tre coppie M20 su cinque in entrambe le griglie, mentre l'errore mediano migliora sulla griglia precedente (0,153 a 0,132) e peggiora su quella successiva (0,117 a 0,154). Per Orione la griglia precedente migliora in entrambe le coppie per la pila pesata.

I risultati limitano l'uso della calibrazione locale al campo e al percorso effettivamente verificati. Servono altre notti di Orione e un confronto nativo con supporto identico. Il campo native nel JSON indica il fit sui pixel originali, eseguito offline.

Riprodurre passando a verifica.py il riscontro della prova M20-Orione tra campi (SHA-256 fissato nel codice). Due esecuzioni hanno prodotto lo stesso JSON. Nessuna prova PixInsight.