# BKL-046 MGC — separazione di mappe quasi collineari

Sul FITS DECam r di Orione le correlazioni fra le componenti additive
e quelle moltiplicative passano da 0,012–0,068 senza piedistallo simulato
a 0,9981–0,9986 con 50.000 ADU aggiunti al livello di illuminazione.
In quest'ultimo caso il numero di condizionamento a un livello e'
fra 32,81 e 37,87, su colonne centrate e normalizzate.

Nel controllo con illuminazione uniforme le due mappe sono identiche.
Un solo livello perde il rango. Due livelli lo ripristinano, ma con
errori opposti da 1 ADU RMS sui due contrasti la separazione ha questa
sensibilita' misurata per ciascuna componente.

| Livelli di segnale | Numero di condizionamento | Errore RMS per componente |
| --- | ---: | ---: |
| 0,99 / 1,01 | 200,00 | 100 ADU |
| 0,90 / 1,10 | 20,05 | 10 ADU |
| 0,75 / 1,25 | 8,12 | 4 ADU |

Il risultato indica che due livelli molto vicini possono separare
le mappe in teoria e portare comunque a errori grandi. Il protocollo
usa un residuo deterministico a segno opposto. Le cifre descrivono
quel caso, senza attribuirgli una probabilita' sul rivelatore reale.

La replica sul K: fisico e' identica byte per byte alla prova da H:.
Il registro e il file di conoscenza v446 legano il controllo all'asse
DIFFUSE_BACKGROUND/2 e conservano i 25 assi aperti. Il controllo non
ha usato PixInsight o un prodotto MGC nativo.
