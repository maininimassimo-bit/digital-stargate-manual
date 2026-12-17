# Riscontro M20 a 1800 arcosecondi

Abbiamo riscaricato otto FITS alle stesse esposizioni del piano congelato, ampliando il ritaglio da 1000 a 1800 arcosecondi. Nella regione in comune, circa 0,98 milioni di pixel per esposizione, valori scientifici e maschere coincidono esattamente dopo una traslazione intera sul rivelatore. La differenza fra WCS resta sotto 0,000000001 pixel nei cinque punti di controllo per esposizione.

| Coppia | Stelle appaiate a 1000 arcsec | Stelle appaiate a 1800 arcsec | Esito |
| --- | ---: | ---: | --- |
| 2018-06-19 / 2018-06-22 | 17 | 65 | 41 stelle sul supporto comune, ripartite fra due metà da 30 e 11 stelle |
| 2018-07-08 / 2018-07-09 | 16 | 61 | La varianza richiesta resta fuori dal dominio del kernel compatto |

Nella prima coppia il P90 del residuo dei momenti scende da 0,368 e 0,379 a 0,070 e 0,072 arcosecondi quadrati rispetto alle immagini senza filtro. Il P90 fotometrico a 7 pixel migliora in una metà, da 0,726% a 0,636%, e peggiora nell'altra, da 1,257% a 1,298%. A 3 pixel peggiora in entrambe. Il secondo esito resta conservato senza estrapolare il kernel fuori dal suo dominio.

L'ampliamento distingue un problema di copertura da un limite del kernel. Queste misure riusano le stesse esposizioni, e nessuna prova PixInsight è stata eseguita.

Si riproduce con gli stessi dossier, Python, NumPy, Astropy e SciPy del test sulle nuove notti. Eseguire acquisisci.py con radice, cartella del piano e un nuovo percorso di acquisizione. Il ricalcolo misura.py usa gli stessi parametri e verifica il manifest acquisizioni-v2.json. Le due esecuzioni hanno prodotto lo stesso SHA-256 279331b0f3d271ad9eb5a8d2ec51d94fc10eeffb9c653868155792d621fd66a5.
