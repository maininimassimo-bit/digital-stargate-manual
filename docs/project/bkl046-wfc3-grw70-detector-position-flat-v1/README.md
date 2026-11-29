# BKL-046 · Posizione sul rivelatore e riferimenti flat nei confronti GRW+70°5824

Ho verificato i 24 FITS delle otto visite e recuperato le coordinate fisiche sul chip dai centroidi archiviati e dagli offset LTV con segno. Ho confrontato le stesse 96 valutazioni di colore e raggio già usate per lo studio del rumore. Per ogni colore uso la separazione maggiore tra le due bande. Le 96 valutazioni riportano lo stesso dither nominale fra le visite appaiate. I centroidi misurati sul chip mostrano spostamenti effettivi. [Confronti di rumore](../bkl046-wfc3-grw70-visit-noise-v1/README.md)

| Separazione effettiva massima nelle due bande | Valutazioni | Scarti oltre tre volte la stima combinata |
| --- | ---: | ---: |
| Fino a 2 px | 6 | 0 |
| Oltre 2 fino a 10 px | 0 | 0 |
| Oltre 10 fino a 50 px | 12 | 4 |
| Oltre 50 px | 78 | 14 |

Le sei valutazioni entro 2 pixel appartengono a una sola coppia di visite su UVIS2, ibbsd5 e ibbsc0, separate da 9,84 giorni. Lo scarto maggiore per questa coppia è 9,31 mmag. La coppia con lo scarto normalizzato maggiore nello studio precedente, ibbsc5 e ibbsy1, separa i centroidi di circa 3.568 pixel nella banda con spostamento maggiore e le osservazioni di circa 313 giorni.

Tutte le coppie hanno gli stessi riferimenti PFLTFILE, DFLTFILE e LFLTFILE nelle rispettive bande. Questo verifica l’identità dei riferimenti indicati in intestazione. Restano da distinguere la risposta residua fra regioni del rivelatore, l’epoca e gli altri cambi di calibrazione, inclusi dark e bias. La coppia ravvicinata offre un controllo descrittivo e le valutazioni condividono visite. L’asse FILTER_COLOR/2 resta aperto. [Protocollo](protocollo.json) · [Risultati per coppia](riscontro.json)
