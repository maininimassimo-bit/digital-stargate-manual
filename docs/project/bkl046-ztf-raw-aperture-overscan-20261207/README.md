# BKL-046 · Varianza d’apertura e correzione overscan nei grezzi ZTF

Il confronto rilegge le tre coppie quasi coincidenti di grezzi CCD08 Q1 e riusa le aperture complete e le maschere DQ del precedente banco. Le stesse differenze di pixel sono confrontate senza sottrazione della mediana di riga, con la mediana delle 30 colonne overscan e con la mediana di ciascuna metà da 15 colonne. In tutti i casi si applica lo stesso detrending affine per cella. Il codice ricalcola il rapporto del banco precedente e verifica in ogni apertura l'identità di varianza della correzione sommata alla differenza di riferimento, incluso il termine di covarianza.

| Apertura | Nessuna correzione overscan | Tutte le 30 colonne | Metà overscan, entrambe le alternative |
| --- | ---: | ---: | ---: |
| 1×8 orizzontale | 0,9575–0,9662 | 0,9687–0,9747 | 0,9725–0,9859 |
| 8×1 verticale | 0,9968–1,0090 | 0,9967–1,0083 | 0,9964–1,0096 |
| 8×8 | 0,9445–0,9870 | 0,9505–0,9972 | 0,9529–1,0128 |

Gli intervalli coprono le mediane delle tre coppie. Il deficit orizzontale si osserva anche senza sottrazione overscan e si riduce con le metà. Il controllo misura la metà overscan esclusa dalla stima della mediana di riga. Per 1×8 i rapporti spaziano da 0,9590 a 1,7348 fra notti e metà; la geometria stretta del campione e la correlazione introdotta dalla mediana condivisa limitano il trasferimento del risultato. Il banco quantifica la sensibilità alla correzione e non identifica separatamente covarianza del cielo, elettronica o loro interazione. Restano provvisori i parametri fisici del sensore e la validazione nativa.

Riproduzione con Python 3.12. Passare a `overscan-aperture.py` la radice con i banchi verificati, gli ingressi del banco del guadagno, il runtime scientifico, la directory del precedente banco delle aperture e un nuovo percorso JSON. Due esecuzioni hanno prodotto lo stesso SHA-256 del JSON decompresso 7fec09594b8dc7673db339685e2553a48b0ddfce813342f6e74e9cb63463f307. PixInsight è rimasto chiuso.
