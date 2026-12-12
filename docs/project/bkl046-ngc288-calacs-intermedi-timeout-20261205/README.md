# BKL-046 · Intermedi CALACS delle pose brevi NGC 288

Le due esposizioni da 10 s hanno ciascuna un prodotto intermedio BLV per la configurazione originale e uno con DRIZCORR impostato su OMIT. Le quattro esecuzioni storiche hanno restituito il codice 124 e si sono fermate prima di generare gli output CALACS completi. Nei quattro intermedi DQICORR, BLEVCORR e BIASCORR sono COMPLETE, mentre PCTECORR, DARKCORR e FLATCORR sono ancora PERFORM.

Su ciascuna posa le matrici SCI, ERR e DQ di entrambi i chip coincidono bit per bit tra le varianti. In totale due riletture confrontano 100.663.296 campioni su 12 matrici e trovano zero differenze, pur con SHA-256 FITS diversi. Il risultato localizza il punto in cui i dati dei due percorsi risultano uguali. L'effetto del cambio sui prodotti finali e la fotometria delle pose brevi restano da verificare.
