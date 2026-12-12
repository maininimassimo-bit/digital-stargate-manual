# BKL-046 · Riferimento analitico per la copertura CFA Drizzle

Il modello usa quattro schemi Bayer, 16 esposizioni, scala 2 e gocce quadrate di lato 0,5 pixel d'ingresso. Gli spostamenti di fase mantengono le gocce allineate alle celle d'uscita. Il controllo limita l'analisi alle 64 celle interne per evitare il ritaglio ai bordi e usa tre segnali costanti distinti per canale.

| Caso | Esito sui quattro schemi |
| --- | --- |
| 16 spostamenti ripetuti | Supporto su 4 celle rosse, 8 verdi e 4 blu |
| 16 spostamenti distinti | Supporto in tutte le 64 celle per ciascun canale, con contributi 1/2/1 |
| Pesi variabili da 1 a 16 | Mappa identica al calcolo inverso indipendente e intensità del canale preservata |
| Omissione di un pixel del rivelatore | Cambia il peso di una sola cella e di un solo canale. Il supporto si azzera se il contributo era unico |

Due esecuzioni del verificatore hanno prodotto lo stesso JSON. Il modello fornisce valori di riferimento per i primi tre assi CFA/Dither/Drizzle del registro. Resta da confrontare PixInsight sugli stessi ingressi, poi misurare gli effetti di gocce sovrapposte, trasformazioni reali e interpolazione a scala angolare appaiata. Nessuna prova nativa è inclusa.
