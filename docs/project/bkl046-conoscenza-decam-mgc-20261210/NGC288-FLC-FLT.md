# BKL-046 · NGC 288, confronto fotometrico appaiato FLT/FLC

Il controllo confronta i prodotti MAST FLT e FLC delle stesse due pose ACS/WFC F606W da 10 s, j9l9abyoq e j9l9ada9q. Le 12 sorgenti, le coordinate di rivelatore, le mappe PAM, le aperture e gli anelli di fondo sono quelli del precedente protocollo. Le due misure di ogni coppia usano gli stessi pixel. [Protocollo FLT precedente](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/e654134436a95db71c8d2f113ca09378f91a7823)

Il bit DQ 4096 è presente al centro dei 24 abbinamenti in entrambi i prodotti. Con la maschera d’archivio nessuna coppia soddisfa il requisito del nucleo completo. La tabella mostra la sensibilità del confronto quando si ignora soltanto il bit 4096 nelle copie in memoria. Sono riportate le coppie che soddisfano i criteri di supporto con entrambi gli anelli di fondo.

| Raggio | Coppie misurabili | Scarto massimo assoluto FLC–FLT |
|---|---:|---:|
| 3 px | 20/24 | 1,35% |
| 6 px | 20/24 | 1,22% |
| 9 px | 18/24 | 1,07% |
| 12 px | 17/24 | 1,30% |

La seconda esecuzione su DSG-Shared ha riprodotto il rapporto. Il confronto quantifica le differenze tra i due prodotti d’archivio nelle aperture utilizzabili con la maschera di prova. Restano da verificare la ricalibrazione autonoma con correzione CTE, l’incertezza del flusso e il recupero fotometrico nelle pose lunghe sature.

Il [riscontro aggregato](NGC288-FLC-FLT-riscontro.json) contiene le impronte dei quattro FITS e del rapporto completo conservato negli archivi fisici.
