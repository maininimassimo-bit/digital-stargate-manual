# BKL-046 — copertura MARS s08 sul centro reale di M20

Il controllo usa il quadrato continuo con semilato 450″ intorno al centro catalografico della Trifida, ICRS RA 270,675° e Dec −22,97166667°. Il campo precedente etichettato M20 era centrato 1,875° più lontano e resta un soggetto distinto. [Identità celeste del campo ZTF](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/61bea937cf350da209bd380f1936643d9f6ccfb1)

Il codice verifica l'impronta di MARS DR2 1.0.3 s08, i metadati XML e l'inventario completo di 363 tessere. Usa un cappuccio sferico che contiene il quadrato e un cappuccio per ciascun rettangolo proiettato TAN. La norma sul rettangolo tangente raggiunge il massimo in un vertice. La disuguaglianza triangolare fornisce il limite inferiore anche per i punti tra i campioni.

| Banda | Rettangoli verificati | Limite inferiore della separazione |
| --- | ---: | ---: |
| B | 73 | 2,3610° |
| G | 73 | 2,3640° |
| Hα | 72 | 2,3600° |
| O III | 72 | 2,3661° |
| R | 73 | 2,3644° |

Tutti i 363 confronti certificano la disgiunzione nel modello geometrico lineare TAN. Il controllo numerico complementare trova zero coperture su ciascuno dei reticoli campionati da 16.641 punti. I due JSON risultano identici byte per byte.

Il risultato vale per il file s08 verificato e le impronte dichiarate. Per il centro reale di M20, s08 è un controllo negativo di disponibilità geometrica. Un caso positivo richiede un riferimento con copertura dimostrata nella banda richiesta e una successiva prova scientifica. L'atlante non è stato decodificato, PixInsight non è stato aperto e nessun criterio scientifico viene chiuso.