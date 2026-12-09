# BKL-046 | Trasferimento del controllo di iniezione a NGC104

Il controllo usa una posa lunga ACS/WFC di NGC104 e quattro ricomposizioni ottenute scambiando i ruoli delle due pose brevi e usando due anelli di fondo. Prima delle iniezioni il programma riproduce byte per byte il confronto già pubblicato. Il confronto trasferisce da NGC288 il profilo gaussiano di FWHM 2,2 pixel, la scelta geometrica delle posizioni, le fasi, la soglia e gli spostamenti di ±0,5 pixel. NGC104 dispone di una ricomposizione con raccordo sulle ali. [Confronto di partenza NGC104](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/a242d4459c1ca0bf6d22cde73f9bac3415ca0758) · [Controllo NGC288](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/2dc5d1399fa6992ab87293c2f355a59d6c10613d)

| Regione | Iniezioni senza picchi preesistenti | Somma diretta | Raccordo sulle ali | Riferimento breve |
| --- | ---: | ---: | ---: | ---: |
| Presso la transizione, contrasto 64 | 32 | 0 | 0 | 4 |
| All'esterno, contrasto 64 | 32 | 32 | 32 | 32 |

Ogni riga riutilizza otto posizioni in quattro configurazioni. I conteggi al contrasto 64 coincidono per tutti gli spostamenti provati. Nelle 24 iniezioni con oltre l'1% del profilo intersecato dalla maschera, la mediana della frazione di flusso trasmesso dal raccordo scende a 0,888 con lo spostamento x di −0,5 pixel e sale a 1,135 con +0,5 pixel. È 1,000 nel controllo senza spostamento. L'ampiezza dei due scarti è maggiore rispetto al campione già misurato su NGC288.

Le sorgenti sono aggiunte a piani già allineati e il calcolo usa la maschera e i pesi originali. I risultati riguardano un'unica sorgente lunga, con prove ripetute sulle stesse coordinate. Restano aperti il comportamento del rivelatore vicino alla saturazione, l'incertezza su più campi e la prova nativa in PixInsight.

Riproduzione con `python -I -S -B misura.py TRANSFER_NGC104 POST_NGC288 PRE_NGC288 BASE_NGC104 RILEVATORE_NGC288 RUNTIME_ASTROPY RUNTIME_SCIPY OUTPUT.json`. Le due esecuzioni hanno prodotto lo stesso JSON.