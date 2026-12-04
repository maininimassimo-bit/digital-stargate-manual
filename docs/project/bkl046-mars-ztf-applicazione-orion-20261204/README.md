# BKL-046 MARS · Verifica dell'applicazione del modello Orion

Il callback candidato verifica la parentela fra riferimento, modello e copia, l'ammissione corrente e la custodia degli originali. Controlla che la copia parta dagli stessi pixel e che la maschera coincida con la sentinella zero. Con la geometria fissata calcola la mediana superiore del modello sull'intero supporto valido e la correzione attesa in float32. Sospende l'applicazione se un valore valido raggiunge una frontiera dell'intervallo. Dopo il calcolo verifica tutti i campioni e il WCS e richiede al custode la rilettura della copia temporanea prima della pubblicazione.

Due repliche hanno riletto il FITS codificato Orion in tutti i 9.461.760 campioni, con 8.813.808 campioni validi. Il modello additivo, il processo grafico e le ricevute di custodia sono simulati. Diciotto scenari anomali hanno impedito la pubblicazione, inclusi saturazione, alterazione di copia o maschera, perdita di ammissione dopo il salvataggio, sostituzione del modello e rilettura difforme. M20 non passa dal callback di trattamento.

Il launcher deve legare le operazioni native, il salvataggio XISF e la rilettura indipendente al processo originale e alla prenotazione R4. Nessuna esecuzione PixInsight, ammissione reale o chiusura scientifica. [Copie codificate Orion e M20](../bkl046-mars-ztf-ingressi-codificati-20261204/README.md)
