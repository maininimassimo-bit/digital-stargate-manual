# BKL-046 N11B — effetto del kernel PSF sul flusso in apertura

Il calcolo rilegge i tre ritagli ACS e riproduce i 12 confronti L2
con i pesi gia' congelati. I risultati coincidono byte per byte sui
due archivi. Non e' stato rifatto il fit sulle stelle escluse.

| Banda | Miglioramento L2 di almeno 5% | Errore di flusso ridotto a 3 px | Scarto fotometrico dopo kernel a 3 px |
| --- | ---: | ---: | ---: |
| F658N | 4/6 | 4/6 | da -4,80% a +2,99% |
| F660N | 6/6 | 5/6 | da -3,02% a +3,10% |

In ogni banda c'e' un caso in cui L2 migliora senza ridurre l'errore
di flusso a 3 px. A 5 px il confronto parte da flussi normalizzati
uguali per costruzione. Dopo la convoluzione, senza rinormalizzare,
gli 11 casi misurabili perdono da 0,028% a 1,107% della frazione
misurata entro l'apertura. Un caso F660N e' escluso per copertura
insufficiente del supporto del kernel.

Il registro e il file di conoscenza v447 legano il controllo all'asse
FILTER_COLOR/3 e mantengono tutti i 25 assi aperti. Il rapporto
riguarda le tre stelle gia' usate, le bande indicate e la fotometria
frazionaria in aperture fisse. Nessuna prova sulla fotometria del
nebuloso e nessun prodotto PixInsight.
