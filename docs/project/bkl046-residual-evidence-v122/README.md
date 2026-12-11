# BKL-046 ? PSF empiriche e ali di GD153

Ho confrontato le ePSF WFC3/UVIS1 standard e dipendenti dal fuoco con i modelli analitici sulle stesse 20 esposizioni. Il fit usa nucleo, fondo e pesi gia' fissati. Le 5.272 misure sulle ali tra 4 e 10 px restano esclusivamente di verifica.

| Banda | Errore mediano sulle ali, circolare | Ellittica | ePSF standard | ePSF con fuoco |
|---|---:|---:|---:|---:|
| F438W | 79,87% | 79,85% | 17,38% | 15,84% |
| F606W | 5,33% | 17,44% | 23,89% | 22,32% |
| F814W | 18,90% | 15,81% | 8,83% | 9,43% |

Il confronto con CALSPEC applica la stessa apertura da 10 px e lo stesso fattore di energia racchiusa a tutti i modelli. In F438W l'errore mediano rispetto a CALSPEC passa dal 12,12% del modello circolare al 5,26% con la ePSF a fuoco variabile. L'apertura r10 misurata direttamente conserva uno scarto di 1,13%. In F606W la ePSF con fuoco non e' la migliore ne' sulle ali ne' sul punto di calibrazione. Il fit con fuoco scelto sul nucleo non garantisce un miglioramento uniforme. Le ampiezze della libreria empirica si riferiscono al supporto finito.

Ho riprodotto le predizioni e il rapporto byte per byte. Un verificatore ricostruisce i valori delle ali, controlla il supporto identico e ricalcola i confronti CALSPEC. Il campione resta GD153 su quattro visite e non offre una soluzione di riferimento astrometrica subpixel. Nessuna esecuzione nativa o chiusura scientifica.
