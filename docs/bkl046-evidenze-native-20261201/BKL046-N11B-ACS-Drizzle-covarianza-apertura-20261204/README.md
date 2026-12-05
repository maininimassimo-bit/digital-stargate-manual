# BKL-046 · Incertezza appaiata del rateo in apertura prima e dopo Drizzle

Il confronto riguarda la stessa sorgente in otto esposizioni ACS/WFC di N11B. Rilegge il confronto congelato con PAM ufficiali e riproduce le 192 righe originali, comprese le 40 escluse per supporto DQ a 0,35″. L'apertura, la selezione DQ, il reticolo, i parametri Drizzle e la procedura di stima del fondo sono fissati.

Ogni pixel valido del ritaglio viene passato singolarmente al motore Drizzle con intensità unitaria e con la mappa pesi originale. Le risposte determinano i coefficienti del rateo ricostruito. I due ratei sottraggono lo stesso piano di fondo stimato sul rivelatore. Il calcolo include l'effetto del fit del piano e conserva la covarianza che deriva dall'uso degli stessi pixel. Due perturbazioni per configurazione verificano il calcolo dei coefficienti contro il motore. I coefficienti ricostruiscono anche i ratei misurati nel confronto precedente e annullano un piano puro entro la tolleranza numerica.

Gli ERR dei FLC sono trattati come deviazioni standard gaussiane indipendenti sul rivelatore. Per il rapporto tra i ratei si confronta la propagazione appaiata con 4.096 realizzazioni Monte Carlo per configurazione. Il massimo scarto relativo tra le deviazioni standard analitiche e Monte Carlo è 3,00%.

| Raggio | Confronti validi | Incertezza appaiata, punti percentuali | Rapporto tra incertezza senza e con covarianza | Intervalli Monte Carlo al 95% che escludono zero |
|---|---:|---:|---:|---:|
| 0,10″ | 64 | 0,00825 … 0,13613 | 9,96 … 100,92 | 63 |
| 0,25″ | 64 | 0,00897 … 0,07225 | 18,98 … 124,02 | 51 |
| 0,35″ | 24 | 0,01389 … 0,06993 | 22,65 … 110,10 | 24 |

I forti rapporti derivano dalla correlazione tra i due ratei d'ingresso e ricostruito, che va da 0,990014 a 0,999936. Le 152 righe riusano le stesse otto esposizioni. Gli intervalli sono condizionati per singola configurazione, senza correzione per confronti multipli. Il modello copre gli ERR dichiarati con covarianza diagonale sul rivelatore. Restano da quantificare la covarianza già presente nei FLC, le incertezze di calibrazione e WCS, la dispersione su una seconda popolazione di sorgenti e il confronto con PixInsight dopo ammissione R4.

Per riprodurre, eseguire verifica.py con radice archivio, cartella di uscita nuova, runtime Astropy/NumPy e runtime Drizzle 2.2.0. Il codice verifica i pin dei riferimenti, riusa la selezione congelata e conserva le chiusure scientifiche a zero. Una seconda esecuzione riproduce il riscontro byte per byte.

[Struttura SCI, ERR e DQ di ACS](https://hst-docs.stsci.edu/acsdhb/chapter-2-acs-data-structure/2-2-acs-file-structure) · [Confronto precedente con PAM ufficiali](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/64cede18824dab0a3288e585b73628e9958df904)
