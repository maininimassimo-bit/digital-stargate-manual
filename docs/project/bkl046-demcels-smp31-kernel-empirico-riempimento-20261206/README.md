# BKL-046 · SMP31 · Kernel empirico non negativo per la posa breve

Sulle 17 coppie ammesse delle otto pose lunghe, si stima un kernel
di allargamento 9×9 sulla griglia tangente da 0,26 arcsec. La
funzione obiettivo confronta le PSF empiriche delle stelle di stima
delle due pose. Il kernel è non negativo, normalizzato a massa uno
e regolarizzato per contenere lo spostamento del centro. Lo
spostamento residuo del kernel resta sotto 0,002 arcsec nelle
17 stime. Il controllo gaussiano usa la covarianza differenziale
della procedura precedente. La stessa scala stellare e lo stesso
supporto di valutazione sono applicati a entrambi i modelli.

| Confronti delle stelle escluse, raggio 2,5″ | RMS mediano gaussiano | RMS mediano empirico | Riduzioni dello scarto |
| --- | ---: | ---: | ---: |
| Scala fotometrica fissa | 6,37% | 5,06% | 147/178 |
| Sola forma a flusso unitario | 6,13% | 4,67% | 151/178 |

Il residuo delle PSF di stima diminuisce in tutte le 17 coppie,
ma la posa c4d_190109_072858 resta un controesempio fuori stima.
Il residuo stellare mediano aumenta da 6,06% a 6,40% a scala fissa
e da 4,33% a 4,55% in sola forma. Il miglioramento aggregato
non permette quindi di sostituire automaticamente il kernel
gaussiano su tutte le pose. Il catalogo è riutilizzato tra coppie.

Il JSON conserva i conteggi delle stelle di stima, gli identificativi
delle stelle di verifica, le esclusioni e i kernel. La prova copre l'allargamento
di immagini stellari con supporto completo. L'impiego del nuovo
kernel sulla maschera vera, la validazione sulla nebulosa e il
bilancio d'incertezza restano aperti.

Le due esecuzioni hanno prodotto lo stesso SHA-256 per il JSON:
88cce486779a80e023889da2f95baf540b3d2e50056eccb7c85218edd58aded2.
