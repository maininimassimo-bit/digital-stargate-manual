# BKL-046 · Varianza d’apertura nelle differenze di grezzi ZTF

Il banco riusa sei esposizioni grezze ZTF da 30 s, in tre coppie quasi coincidenti di CCD08 Q1, con separazione temporale di 39–79 s. Rilegge byte, maschere DQ, orientamento, livelli e controllo WCS del precedente banco del guadagno. Il confronto sottrae i due grezzi già corretti per la mediana riga dell'overscan, senza ricampionare. Conserva le 121, 115 e 121 celle stabili del banco precedente e usa solo aperture disgiunte integralmente DQ zero in entrambe le immagini.

Il rapporto è la varianza della somma di apertura divisa per il numero di pixel e per la varianza dei pixel effettivamente inclusi. Si sottrae un piano affine dalla differenza in ogni cella da 256 px e si conserva anche il risultato senza questa sottrazione. Il controllo mescola le stesse differenze di pixel tra aperture con seme fisso, distruggendo l'ordinamento spaziale. Le dimensioni in tabella sono righe per colonne.

| Notte UTC | 1×8 | 8×1 | 4×4 | 8×8 |
| --- | ---: | ---: | ---: | ---: |
| 8 luglio | 0,9687 | 1,0083 | 0,9765 | 0,9972 |
| 9 luglio | 0,9747 | 1,0077 | 0,9746 | 0,9733 |
| 31 luglio | 0,9694 | 0,9967 | 0,9704 | 0,9505 |

Sono mediane tra celle. Per 1×8, il controllo permutato ha mediane 0,9987–1,0034. Per 8×8, il 10° e il 90° percentile tra celle attraversano l'unità in tutte le notti. Il 9 luglio la mediana 8×8 passa da 1,0288 senza piano a 0,9733 con piano. La variazione con direzione, supporto e scala è quindi visibile già nelle differenze prima del ricampionamento, ma il test non isola stabilità del cielo, variabilità subpixel, correzione di riga e covarianza elettronica. I percentili non sono intervalli di confidenza. Il rapporto non è una calibrazione assoluta del sensore né una misura nativa.

Riproduzione con Python 3.12. Passare a `covarianza-aperture.py` la radice con i banchi verificati, la directory degli ingressi del banco del guadagno, il runtime scientifico e un nuovo percorso JSON. Due esecuzioni hanno prodotto lo stesso SHA-256 823c4fd64e6078b84342b6bafcb6d6a13b94a4e6fbe9e99ac312a111cab71b58. PixInsight è rimasto chiuso.
