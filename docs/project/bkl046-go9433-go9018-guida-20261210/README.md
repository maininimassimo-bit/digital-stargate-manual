# BKL-046 — Telemetria di guida delle pose GO9018

I file JIF e JIT identificano i membri delle due associazioni del programma GO9018. Per entrambe le pose da cinque secondi il comando chiedeva guida fine, ma il JIF riporta guida effettiva giroscopica e fallimento di acquisizione delle stelle guida con codice `SREXCP1`. I tre e quattro campioni delle relative finestre JIT hanno tutti `TakeData=0` e nessun valore valido per la media del jitter V2/V3. I file FLT riportano invece `FGSLOCK=FINE` e `EXPFLAG=NORMAL`.

Le finestre JIF terminano quattro secondi prima di `DATE-OBS/TIME-OBS` dei due FLT. Il riscontro documenta un'anomalia di guida e la discrepanza temporale. Non dimostra lo spostamento assoluto delle immagini o lo stato esatto del puntamento durante l'intera integrazione.

Il controllo GO10569 da dieci secondi riporta guida fine effettiva e quattro campioni con `TakeData=1`. I valori RMS JIF sono 3,2 e 4,3 milliarcosecondi. Questo controllo è distinto dall'uso fotometrico, per il quale le regioni d'interesse risultano sature.

Risultati identici su H e K. Il rendiconto v475 conserva le anomalie e mantiene aperta la validazione della linearità. [Documentazione Hubble sui registri osservativi](https://hst-docs.stsci.edu/hstdhb/5-observation-logs/5-2-using-observation-logs)
