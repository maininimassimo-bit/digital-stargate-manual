# BKL-046 — Limite di copertura dopo la maschera IGAPS al bordo sinistro

L’inventario fissato contiene al massimo 13 celle geometricamente coperte al bordo sinistro. Dopo le 9 verificate in v156, nessun abbinamento composto esclusivamente da esposizioni inutilizzate aggiunge una cella. Questo esito riguarda l’inventario esaminato. Una seconda selezione geometrica, completata prima di leggere le intensità, cerca la copertura massima consentendo il riuso tra abbinamenti. Conserva quattro esposizioni distinte all’interno di ciascun abbinamento e privilegia il minor numero di nuove esposizioni. [Verifica v156](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/9023a455f703b928b403cb267f4e398654314e09)

Quattro abbinamenti con sei nuove esposizioni e alcuni dati condivisi aggiungono quattro celle al bordo sinistro. I trenta fotogrammi FITS riproducono i 40 punti comuni minimi in tutte le celle previste. La copertura misurata sale a 93 celle su 192. Le posizioni dei punti sono le stesse in H-alfa e r.

| Esclusione | Totale celle | Sinistra | Destra | Alto | Basso |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nessuna | 93 | 13 | 14 | 17 | 19 |
| Quarto più luminoso in almeno una vista | 59 | 6 | 10 | 8 | 13 |
| Quarto più luminoso in entrambe le viste della coppia | 68 | 7 | 12 | 13 | 13 |

Il requisito di 12 celle per bordo passa prima delle esclusioni e fallisce con entrambe le regole di mascheratura. Le classifiche sono relative alla singola vista H-alfa, con supporto in r. Il riuso sostiene una misura di copertura e lascia dipendenze tra abbinamenti. Gli ingressi non misurati restano esclusi dai conteggi. Una maschera per l’intero campo richiede una fonte di intensità accoppiata con supporto più ampio, oppure un diverso disegno scientifico fissato prima della verifica. Zero chiusure scientifiche.
