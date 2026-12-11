# BKL-046 — Maschere AstroDrizzle con iniezioni in Omega Centauri

AstroDrizzle 3.11.0 ha ricalcolato le maschere sulle copie FPR con 116 iniezioni a posizioni prefissate. La configurazione DQ256 e la WCS attiva coincidono con il replay senza iniezioni. La verifica ha riprodotto i riepiloghi byte per byte e controllato gli incrementi SCI, le quattro maschere e i bit DQ diversi da 4096. Le pose registrate di partenza conservano le impronte previste.

Fra i 64 transitori sintetici, 39 generano un veto al centro e 25 conservano il centro accettato. La regola sperimentale riammetterebbe 27 dei 39 centri esclusi con il pixel gemello più vicino e 24 con quattro pixel gemelli utilizzabili.

| Forma transitoria | Iniezioni | Centri esclusi da AstroDrizzle | Riammessi con campione più vicino | Riammessi con quattro campioni |
| --- | ---: | ---: | ---: | ---: |
| Impulso singolo | 16 | 11 | 4 | 3 |
| Due pixel di pari ampiezza | 16 | 8 | 4 | 4 |
| Pixel adiacente più intenso | 16 | 10 | 9 | 8 |
| Eccesso diffuso | 16 | 10 | 10 | 9 |

Fra i 52 segnali persistenti sintetici, quattro generano un veto al centro. Uno rientra con il campione più vicino e zero con quattro campioni. I conteggi si riferiscono al centro assegnato. Il rapporto conserva anche le esclusioni nei pixel vicini e i cambi di stato sull'intera immagine.

La prova usa una sola coppia di immagini con ERR invariato e forme sintetiche. Misura la generazione e la riammissione del veto. Il recupero del flusso, la sensibilità su scene indipendenti e i criteri scientifici di BKL-046 restano aperti.
