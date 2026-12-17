# BKL‑046 · Controllo dell'estrapolazione del fondo DECam

Ho confrontato il fondo affine e il fondo con termine radiale sulle stesse aperture di controllo, nei campi NGC 1365 e M83. La griglia fissa di 5×7 posizioni per CCD e visita produce 420 posizioni per campo. Sono state escluse le posizioni entro 18 arcsec da una sorgente Gaia DR3 con G ≤ 19,5 e quelle che falliscono i controlli DQ. Entrambi i modelli usano gli stessi pixel dell'anello di fondo fra 7,5 e 9 arcsec, con tre fasce di uguale area. Il confronto nell'apertura conserva anche i flussi residui negativi.

| Campo | Posizioni utilizzabili | Residuo assoluto mediano, fascia 4–6 arcsec, radiale/affine | Residuo assoluto mediano, apertura di 6 arcsec, radiale/affine |
| --- | ---: | ---: | ---: |
| NGC 1365 | 339/420 | 3,51 | 4,29 |
| M83 | 226/420 | 4,13 | 5,84 |

Il residuo assoluto mediano nella fascia 4–6 arcsec è maggiore con il modello radiale in tutte e sei le pose, con rapporti fra 3,10 e 4,36. Il modello radiale riduce tale residuo nominale in 63 posizioni su 339 in NGC 1365 e in 36 su 226 in M83. Il vantaggio occasionale sulle fasce dell'anello esterno non si traduce quindi in un vantaggio nell'apertura in questo campione.

La prova misura residui del cielo osservato che possono includere emissione diffusa o sorgenti non comprese nel catalogo fino a G = 19,5. Le posizioni della stessa posa e le pose ripetute possono essere correlate. L'esito riguarda i quattro CCD osservati. Restano da verificare la ricostruzione delle ali sotto sorgenti reali e la generalizzazione a campi e strumenti indipendenti.

La replica è identica byte per byte. PixInsight è rimasto chiuso e le chiusure scientifiche restano a zero.

| Riscontro | SHA-256 |
| --- | --- |
| Codice di misura | 1818a274c3e3bb5b2f553214dc07a69197ebdf0a5cfa792de223f834b4577f09 |
| Rapporto e replica | c15a4d7ac8d8525095a7d2fb7301edc7e114589eaf5af510045bfaf518bc0f8b |
| Archivio del controllo su H | 288f598a391278914a945cf61fde7430914ffddb3c58b3fc38787404f48dc6a8 |
