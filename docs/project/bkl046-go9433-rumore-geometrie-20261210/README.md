# BKL-046 | Propagazione del rumore per geometria

Le due esecuzioni hanno letto le copie fisiche H e K e prodotto lo stesso
riscontro. Entrambe riproducono byte per byte v487. L'analisi usa la stessa
coppia di esposizioni HST da 10 s e lo stesso riferimento A8 da 1 s.

| Blocchi bilineari, altezza × larghezza | N | MAD con ERR diagonale | MAD con riuso dei pixel | Fattore previsto mediano |
|---|---:|---:|---:|---:|
| 1 × 1 | 73.042 | 1,019 | 1,019 | 1,000 |
| 1 × 4 | 14.966 | 1,199 | 1,019 | 1,176 |
| 4 × 1 | 15.091 | 1,239 | 1,041 | 1,200 |
| 2 × 2 | 15.754 | 1,297 | 1,027 | 1,269 |
| 4 × 4 | 2.657 | 1,453 | 1,044 | 1,399 |
| 8 × 8 | 204 | 1,581 | 1,152 | 1,460 |

Sulle stesse 2.657 celle 4 × 4 si ottengono 10.628 strisce per orientamento.
Il fattore previsto è 1,176 per le strisce orizzontali e 1,200 per quelle
verticali. La differenza resta visibile a supporto uguale. Il rapporto
completo include anche il vicino più prossimo e la ripartizione per regione.

Per questa coppia il riuso dei pixel spiega gran parte del divario con ERR
diagonale. Nei blocchi 8 × 8 la MAD corretta resta 1,152 e il campione cala
a 204 blocchi. La maschera cambia il supporto fra dimensioni e la coppia
non permette di isolare le cause dello scarto residuo. Restano aperti il
confronto su esposizioni indipendenti aggiuntive e la validazione nativa.
