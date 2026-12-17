# BKL-046 ? Contrasto tra gli ordini di posa nelle immagini IGAPS

Ho elaborato tutte le 22 coppie congelate in 11 notti con pose di circa 30 secondi. Ho mantenuto la posa nominale al numeratore in entrambi gli ordini. La scala di riferimento usa solo stelle che escludono CCD 2 in entrambe le pose. Il contrasto per notte sottrae dalla mediana con offset per primo la mediana con nominale per primo, usando solo stelle CCD 2 in entrambe le pose.

Sette notti soddisfano i criteri per entrambe le coppie. Quattro contrasti sono positivi e tre negativi. La mediana descrittiva e' +0,01165 in log del rapporto. Il test confermativo richiede tutte le 11 notti ed e' quindi non valutabile. Nessuna notte e' stata sostituita. Tutte le esclusioni riguardano la coppia con nominale per primo.

| Notte | Campo | Stelle CCD 2 in entrambe le pose | Calibratori |
|---|---|---:|---:|
| 2008-07-24 | 5556 | 0 | 0 |
| 2013-08-12 | 5018 | 0 | 0 |
| 2013-09-06 | 6447 | 11 | 68 |
| 2013-10-29 | 7062 | 10 | 94 |

Il contrasto resta una misura fra campi diversi osservati nella stessa notte. L'esito non distingue gli effetti del campo e della sequenza e non si trasferisce alla coorte 2003 di pose brevi. Per un nuovo campione, conviene fissare un controllo di copertura delle aperture prima di leggere i residui e mantenere il livello di confronto per notte.

Tre interrogazioni a Gaia@AIP hanno superato il timeout. Ho suddiviso esattamente ciascun rettangolo, mantenuto le soglie e verificato l'unione delle risposte. Un secondo programma ha ricalcolato il criterio dalle aperture archiviate. Il replay della misura riproduce byte per byte i due file dei risultati. NOISE_FLUX/3 resta aperto. [Indice IGAPS](https://www.star.ucl.ac.uk/IGAPS/images/) e [Gaia DR3](https://gaia.aip.de/metadata/gaiadr3/gaia_source/).
