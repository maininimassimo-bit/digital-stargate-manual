# BKL-046 · A826 · Finestre OH sui canali dei cubi

La griglia ESO storica ha canali distanziati di 1,25 Å. Le cinque
finestre applicate prima del drizzle sui pixel del rivelatore
diventano tre combinazioni di canali sul cubo. La selezione usa i
centri dei canali con intervalli chiusi e nessuna interpolazione.

| Variante | Canali blu, nucleo e rosso, indice da zero |
|---|---|
| Nominale e le due larghezze alternative del nucleo | 4, 5, 7 |
| Bande laterali più vicine | 4, 5, 6 |
| Bande laterali più lontane | 3, 5, 7 |

Il nucleo occupa il solo piano 5 in tutti i casi. La differenza fra
larghezze osservata prima del drizzle non è direttamente misurabile
con questi canali. Le bande vicine e lontane corrispondono anche ai
due contrasti simmetrici già definiti per i cubi. La misura
sull'archivio storico e la replica coincidono, con SHA-256
4f9737ec8e11e1273520c6eaf49625af3ffda03ba8267f9d5f1813da5f5f971.

Il lettore dei cinque futuri cubi verifica le impronte, il WCS,
le unità, l'ordine delle pose e le varianze positive. Confronta tutte
le combinazioni solo su voxel spaziali validi per tutti i canali
selezionati. Due prove con un cubo storico e quattro omissioni
simulate hanno recuperato le perturbazioni introdotte e respinto
un FITS alterato. SHA-256 del collaudo
d24b034275a8f76b5e95d9fe5b2d3c02ab4ec398d59dc621dc2c22ade3a233d0.
I cinque cubi della nuova elaborazione rimangono da esaminare.
