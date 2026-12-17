# BKL-046 | Rumore indipendente e correlazione dopo Drizzle in N11B

Il modello introduce rumore gaussiano indipendente a varianza costante nei tassi di ingresso delle singole pose. Usa le maschere DQ, la proiezione e le esposizioni originali. Per ogni configurazione sono generate 128 coppie di immagini: la stessa coppia sintetica è proiettata con pixfrac 0,7 e 1,0. I residui sono misurati sullo stesso supporto delle osservazioni, dopo aver rimosso lo stesso modello di piano. Il programma riproduce byte per byte il rapporto empirico precedente. [Confronto empirico a supporto identico](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/eccf1938dc818f40d36cc9db4f8f5510a4d2c5c3)

| Scala | Distanza | Direzione | Differenza mediana osservata | Mediana dei valori centrali simulati | Osservazioni nell'intervallo simulato 5°–95° percentile |
| --- | --- | --- | ---: | ---: | ---: |
| 0,025″/pixel | 0,05″ | Orizzontale | +0,058 | +0,055 | 12/12 |
| 0,025″/pixel | 0,05″ | Verticale | +0,057 | +0,059 | 11/12 |
| 0,05″/pixel | 0,05″ | Orizzontale | +0,090 | +0,088 | 10/12 |
| 0,05″/pixel | 0,05″ | Verticale | +0,101 | +0,093 | 11/12 |

La differenza è la correlazione di Pearson con pixfrac 1,0 meno quella con pixfrac 0,7. A 0,05″, la sola proiezione di ingressi con rumore indipendente genera aumenti comparabili a quelli osservati. A 0,10″, 7 confronti su 48 cadono sotto il quinto percentile condizionato e nessuno sopra il 95°. Il risultato conserva queste discrepanze.

Le 48 misure per distanza riusano quattro coppie di pose e tre ritagli. I percentili sono descrittivi per configurazione. Il modello non include la covarianza propria dei FLC, errori di registrazione, rumore dipendente dal segnale o residui del cielo. Il controllo lascia aperte la calibrazione del modello fisico, l'incertezza su campi esterni e il confronto nativo.

Riprodurre con `python -I -S -B misura.py RISCONTRO_PRECEDENTE SUPPORTO_IDENTICO BASELINE_DQ PIANO_ERR RUNTIME_ASTROPY RUNTIME_DRIZZLE ARCHIVIO OUTPUT.json`. Le repliche hanno prodotto lo stesso JSON.