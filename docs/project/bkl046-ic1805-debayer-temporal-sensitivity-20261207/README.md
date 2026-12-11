# BKL-046 · Replica su IC 1805 della sensibilità alle pose

Si ripete il controllo M8–M20 sulle 32 stelle di IC 1805 escluse dall'adattamento, con le calibrazioni provvisorie A e B. L'acquisizione di riferimento serve alla geometria. Le 38 pose che contribuiscono alla ricostruzione formano 19 coppie adiacenti secondo l'ordine del manifesto e la suddivisione interlacciata. Geometria, maschere originali, pesi, metodi di ricostruzione e fotometria rimangono fissati. La riproduzione offline controlla i flussi originali prima delle esclusioni contro il rapporto di riferimento.

Il supporto comune a tutte le esclusioni conserva 22 delle 31 stelle misurabili nella baseline in rosso e blu e tutte le 32 in verde, in entrambe le calibrazioni. Nell'analisi per singola coppia ogni stella deve essere stata usata in entrambe le pose rimosse e resta soggetta alla soglia del 95% di supporto comune. Prima e dopo la rimozione si confrontano gli stessi campioni sullo stesso supporto. Rimangono 19–27 stelle per coppia in rosso e blu e 19–28 in verde.

| Calibrazione, blu | P90 debayer meno CFA, completo | P90 debayer meno CFA, ridotto | Vantaggio perso / guadagnato |
| --- | ---: | ---: | ---: |
| A | −0,834 a +0,227 pp | −0,668 a +0,711 pp | 2 / 4 su 19 |
| B | −0,420 a +0,028 pp | −0,681 a +0,519 pp | 5 / 0 su 19 |

Valori negativi indicano minore disaccordo fra le metà con debayer anticipato. Il segno in blu dipende in parte dal supporto e dalle stelle usate già nel caso completo. A parità di tali elementi entro ciascuna coppia, togliere le due pose lo cambia in sei casi in A e cinque in B. La sensibilità alle pose osservata su M8–M20 si ritrova qui, con frequenze e direzioni dipendenti dalla sequenza e dalla calibrazione. Le esclusioni condividono esposizioni e non stimano una probabilità per nuove osservazioni. Restano aperte la calibrazione assoluta e la validazione nativa.

Riproduzione con Python 3.12. Passare a `sensibilita-temporale-ic1805.py` un nuovo percorso di uscita, la radice delle fonti congelate, la directory dei pacchetti e la directory delle DLL del runtime. Il rapporto JSON decompresso ha SHA-256 af7fd6abfd4866daffbc4c7fd62adc1e50037abe233f7fe1aa1901142ef298c5. PixInsight è rimasto chiuso.
