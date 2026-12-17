# BKL-046 · Riscontro Hα indipendente sulla griglia DECam

Ho proiettato i due campi custoditi dell'atlante SHASSA sulle tessere del [confronto DECam a quattro esposizioni](BKL-046-MARS-DECAM-REPLICA-RESIDUI-v1.md). Ogni tessera richiede almeno il 90% di coordinate con un pixel valido. La mediana Hα usa una sola volta ciascun pixel distinto dell'atlante. Il confronto riguarda l'intera estensione geometrica della tessera. Gli errori DECam provengono dal supporto già selezionato con DQ e maschera Gaia.

Il campo SHASSA 153 copre tutte le 62 tessere di M20 con una predizione fuori campione. Le mediane vanno da 70,05 a 4.752,6 Rayleigh. La correlazione di rango tra intensità Hα e riduzione dell'errore quadratico rispetto alla previsione costante è −0,441. Il campo 119 non raggiunge la copertura minima su alcuna di queste tessere. Entrambe le mappe mancano la copertura minima sulle 61 tessere di Orion.

Il valore descrive un'associazione sul supporto disponibile, con dipendenza spaziale tra tessere. Il confronto usa Hα in banda stretta e non qualifica il fondo DECam in banda r, la sua incertezza o una causa del residuo. Restano da qualificare un riferimento ottico di banda comparabile e la prova nativa. Nessuna chiusura scientifica.

Le due esecuzioni hanno prodotto gli stessi byte. Astropy ha segnalato una scheda FITS `PDAY` non standard. Le coordinate sono derivate dal WCS e il programma verifica esplicitamente le unità dei pixel e il supporto.

- SHA-256 archivio H di `BKL046-MARS-DECam-SHASSA-v1.zip` `a7fe069f50f94f0bb4ba93de4d12bd58fc4d4f290ec6a1cfbee231c56997054c`
- SHA-256 riscontro `3f72bdd7c6fa5f9eddd9736c49d2a51499194696f3e934eac3c674bb9f1a6aa4`
