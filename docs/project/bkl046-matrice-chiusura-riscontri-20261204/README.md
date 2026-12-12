# BKL-046 · Matrice dei riscontri residui

La verifica rilegge la matrice v697 e il file di conoscenza v14 dal commit della PR #659. Confronta byte e impronte con H: e riconcilia tutti i 25 assi e i 19 criteri finali. I criteri restano aperti. Il rapporto associa a ogni famiglia i riferimenti GitHub riletti e la successiva prova necessaria.

| Famiglia | Prossima evidenza necessaria |
| --- | --- |
| CFA, dither e Drizzle | Campo indipendente con riferimento astrometrico e riscontri separati su registrazione, risposta fotometrica e rigetto. |
| Fondo diffuso | Campo riservato con riferimenti per fondo e flusso diffuso, soglia di copertura fissata e confronto fra i rami nativi applicabili. |
| Filtri e colore | Spettro pubblicato della sorgente 617 o riferimento verificabile equivalente. Misura della risposta strumentale e confronto SPCC con incertezza. |
| Rumore e flusso | Copertura degli intervalli su visite disgiunte con riferimento fisico e prova dei processi nativi. |
| PSF e campionamento | PSF del prodotto sottratto da sorgenti di emissione o kernel di riduzione, e verifica fuori campione. |
| Saturazione e sovrapposizione | Pose corte e lunghe con flag fisici, conteggio dei mancati recuperi e dei falsi sdoppiamenti fuori campione. |
| Versione e backend | Fiducia e firme sul soggetto MARS, commissioning, riconciliazione e ammissione R4, poi osservazione PixInsight e rilettura degli output nativi. |

Il confronto di NGC 1850 usa già l’identificazione catalografica della sorgente 617. La verifica aggiuntiva delle URL dirette FITS e FITS compressi presso i mirror CDS e CfA ha restituito HTTP 404. Il catalogo è un riferimento per l’identità e la fotometria, mentre il file spettrale resta da acquisire. [Catalogo VizieR](https://tapvizier.u-strasbg.fr/viz-bin/VizieR-3?-source=J%2FMNRAS%2F518%2F1505)

Le due riletture producono lo stesso SHA-256. I 675 originali remoti e i 33 originali riservati su H: restano nella matrice della consegna. L’accettazione finale e la ricostruzione dalla sola piattaforma restano aperte. Nessun criterio viene promosso.

[Matrice precedente](../bkl046-matrice-chiusura-v697/README.md) · [File di conoscenza v14](../../bkl046-evidenze-native-20261201/DSG-conoscenza-GO9433-N11B-v14-20261204/README.md)
