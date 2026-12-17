# BKL-046 · Maschera del fondo stimata sulle altre notti ZTF

La prova ripete le iniezioni pixel su quattro notti per campo. Per ogni notte misurata, la maschera usa le intensità delle altre tre e il supporto DQ comune a tutte e quattro. Si sottrae un piano affine preliminare in ogni notte di addestramento. Una cella è protetta se il suo residuo positivo supera due scale MAD in almeno due notti di addestramento. La protezione si estende alle vicine per lato. I parametri sono fissati nel codice. Una perturbazione artificiale delle intensità della notte misurata verifica che queste non entrino nella costruzione della sua maschera.

Si ottiene il riscontro sottraendo i residui fotometrici con e senza iniezione. Sono riportati il piano senza maschera, la maschera congelata sui dati prima dell'iniezione e la maschera ricalcolata dopo l'iniezione. In tal modo si misura anche il contributo dovuto ai cambiamenti di maschera. Come riferimento separato è conservato il controllo che usa la forma iniettata nota.

| Caso | Flusso conservato senza maschera | Maschera dalle altre notti |
| --- | ---: | ---: |
| M20, centro, sigma 160 px, picco 4 DN | 18,53–18,67% | 18,53–18,67% |
| M20, centro, sigma 64 px, picco 16 DN | 44,92–44,98% | 65,89–67,07% |
| Orione, centro, sigma 160 px, picco 16 DN | 91,30–91,31% | 94,72–95,80% |
| Orione, lato basso X, sigma 160 px, picco 4 DN | 94,88–94,90% | 78,22–91,74% |

Nel caso largo e debole di M20 nessuna cella dell'apertura viene protetta. Nei quattro casi a 4 DN misurabili in M20 la maschera resta vuota. Il controllo che usa la forma nota conserva 94,64–95,32% nel caso largo centrale di M20. In Orione vicino al limite, l'adattamento della maschera cambia la fotometria anche senza aggiungere celle protette nell'apertura. La prova riguarda una sola regola a parametri fissi su questi due campi. I residui delle altre notti possono condividere struttura celeste e sistematiche, quindi le quattro misure non sono repliche indipendenti. La valutazione su morfologie e campi tenuti da parte e il confronto nativo restano aperti.

Riproduzione con Python 3.12. Passare a `maschera.py` le directory delle acquisizioni v3, del banco tra notti, del runtime scientifico, del banco di iniezione pixel e un nuovo percorso JSON. Due esecuzioni hanno prodotto rapporti identici. PixInsight è rimasto chiuso.

SHA-256 del rapporto: a76113de2b4df22ddc01e21bb9f9b6ab43295c708b12ac54d7cf4d3b3b50d7de.
