# BKL-046 ? Flusso delle PSF su GD153 rispetto a misure WFC3 e CALSPEC

Ho usato 20 esposizioni di GD153 su quattro visite, tutte con un'apertura a 10 px priva di flag DQ secondo il controllo congelato. Il fit usa il nucleo entro 4 px, con mappa PAM, pesi ERR e fondo dell'anello esterno. Il primo riferimento usa i 5.272 pixel misurati da 4 a 10 px, esclusi dal fit. Il secondo e' il tasso sintetico CALSPEC con la risposta UVIS1 congelata al 26 giugno 2009.

| Banda | Pose | Errore assoluto mediano sulle ali, circolare / ellittica | Errore assoluto mediano del flusso totale rispetto a CALSPEC, circolare / ellittica | Apertura r10 corretta per energia racchiusa |
|---|---:|---:|---:|---:|
| F438W | 7 | 79,9% / 79,9% | 19,82% / 19,68% | 1,13% |
| F606W | 6 | 5,33% / 17,44% | 9,84% / 7,80% | 0,58% |
| F814W | 7 | 18,90% / 15,81% | 14,18% / 11,11% | 0,63% |

In F438W entrambi i modelli sottostimano le ali in tutte e sette le pose. In F606W la griglia ellittica avvicina il flusso totale al riferimento CALSPEC e peggiora la previsione delle ali. Le stime di centro toccano il bordo della griglia in 14 pose su 20 per ciascun modello. Una verifica successiva deve controllare la dipendenza dall'intervallo di ricerca e includere un riferimento astrometrico esterno.

Il tasso CALSPEC dipende dalla risposta d'epoca fissata e i risultati riguardano una sola stella. L'apertura e il fit condividono la stessa calibrazione del rivelatore. Il replay riproduce byte per byte i dati derivati e il rapporto. Nessuna prova nativa. PSF_PIXEL/1, PSF_PIXEL/2 e FILTER_COLOR/3 restano aperti.
