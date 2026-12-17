# BKL-046 — Omega Centauri, sensibilità alle pose gemelle

Il replay conserva tutte le 892 righe della candidata FPR con `driz_sep_bits=256`. L'esperimento a posteriori riguarda soltanto le tre righe della posa lunga `idva07osq` per cui la nuova maschera ha escluso 11 pixel con il bit 4096 rispetto all'archivio. Nelle copie in memoria si rimuove esclusivamente quel bit a posizioni selezionate tramite la posa gemella allineata `idva07owq`, mantenendo gli elettroni originari, gli altri flag e i criteri fotometrici congelati.

| Selezione | Pixel riammessi | Misure ottenute | Accordo entro il 5% con entrambe le pose brevi |
| --- | ---: | ---: | ---: |
| Quattro campioni vicini accettabili nella gemella | 7 su 11 | 0 su 3 | 0 su 3 |
| Campione più vicino accettabile nella gemella | 11 su 11 | 3 su 3 | 1 su 3 |

Con quattro campioni il supporto passa a 429, 429 e 430 pixel. In ciascun caso resta almeno una lacuna sulla scia. Con il campione più vicino il supporto passa a 430, 431 e 431. L'unica stella entro soglia è Gaia DR3 6083702088238634880, già entro soglia con la maschera d'archivio. Gli altri due casi arrivano a scarti assoluti massimi del 5,73% e del 6,27%. Le misure dirette sulla posa gemella si fermano per contenimento della scia o supporto comune insufficiente.

La prova quantifica la sensibilità al veto. La posa gemella da sola lascia indeterminata la natura dei flag nei pixel della prima posa. Il risultato resta diagnostico e produce zero chiusure scientifiche, senza sostituzione di pixel o modifica delle maschere di produzione.

Il verificatore usa le fixture del replay FPR e i percorsi pinned nelle evidenze precedenti. Il JSON di risultato registra le impronte SHA-256 dei tre input logici. Il report sul vicinato è incluso nell'archivio.
