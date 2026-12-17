# BKL-046 — Verifica ai pixel della coppia VPHAS+ complementare per M20

Il test rilegge la coppia originale e riproduce le 115 celle qualificate sulle 154 celle fissate. Poi usa la nuova immagine NB659 `ADP.2015-05-11T10:20:31.797` con la posa r `ADP.2015-05-11T10:20:45.120`. Il FITS aggiuntivo è verificato tramite l’impronta dell’acquisizione. Le associazioni delle mappe di confidenza sono fissate dal DataLink precedente.

Si mantengono lo stesso CCD nelle due bande, confidenza almeno 90 e almeno 20 campioni comuni su 25 per cella. Si calcola lo stesso residuo NB659 su r per CCD. La nuova coppia viene usata solo quando la cella manca nella coppia originale. Le esposizioni NB659 non sono mescolate all’interno di una cella.

| Riscontro | Celle qualificate |
| --- | ---: |
| Coppia originale | 115 |
| Coppia candidata | 8 |
| Aggiunte alla coppia originale | 0 |
| Unione misurata | 115 |
| Unione necessaria | 124 |

I conteggi di settore restano 36, 21, 26 e 32 a fronte del minimo di 24. Tutte le otto celle della nuova coppia erano già qualificate. Il limite geometrico precedente di 128 non si conferma al controllo sui pixel. Nessuna maschera è stata applicata a ZTF. Le due alternative che sostituiscono anche la posa r richiedono un controllo separato delle mappe di confidenza e della corrispondenza dei CCD, prima di riaprire la prova protetta.

Per riprodurre, usare `misura.py` con la radice H:, le directory della prova Orione/M20, del Cigno, dei ritagli M20 a 1800 arcsec, del controllo DQ in coordinate celesti, del modello sul cielo, della prova con maschere note, delle verifiche SHASSA e VPHAS+, della selezione della coppia complementare, il runtime scientifico NumPy/Astropy e un nuovo percorso JSON. Impostare `OPENBLAS_NUM_THREADS=1`. I due riscontri sono identici e hanno SHA-256 `6821ba8d15ebc253a72429369a3572908ba640f65ff3cd2c7ff008b9fa48ed48`.

Based on data obtained from the ESO Science Archive Facility with DOI: [10.18727/archive/65](https://doi.org/10.18727/archive/65).
