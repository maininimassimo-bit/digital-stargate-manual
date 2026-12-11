# BKL-046 — Copertura di una maschera ausiliaria IGAPS per IC 1805

Ho ricostruito i 46 fotogrammi H-alfa e r dei tre abbinamenti IGAPS già fissati sulla griglia di 192 celle di IC 1805, con le maschere Gaia, la confidenza del rivelatore e le soglie di campionamento già documentate. Per ogni abbinamento accetto una cella soltanto con almeno 40 punti comuni alle due viste e ai due filtri. Il risultato riproduce le coordinate e i conteggi di supporto del dossier precedente. [Dossier delle giunzioni IGAPS](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/42cb18814042e2a3e56dd85894051c28e6207dbe/docs/project/bkl046-ic1805-igaps-heldout-seams-v1)

| Abbinamento | Celle comuni | Celle nella fascia luminosa di entrambe le viste | Jaccard |
| --- | ---: | ---: | ---: |
| 0842/0842o, 2013 | 19 | 5 | 1,00 |
| 0857/0857o, 2003 | 18 | 4 | 0,67 |
| 0872/0872o, 2003 | 18 | 5 | 1,00 |

Ho classificato il quarto superiore delle celle in ciascuna vista come candidato da escludere. In questo campione la classifica H-alfa e quella con correzione del continuo tramite il coefficiente stellare fissato producono le stesse liste. Questo riguarda la classifica locale delle celle ed evita di porre a confronto gli zeri assoluti fra puntamenti. La selezione non misura il flusso H-alfa assoluto.

Le tre coppie misurano insieme **55 celle distinte su 192**. Escludendo 16 celle segnalate da almeno una vista restano 39 celle con copertura. Escludendo soltanto le 14 segnalate da entrambe ne restano 41. Entrambe le varianti falliscono il requisito di 12 celle per lato nelle partizioni fissate. Il bordo sinistro ha zero celle misurate, anche prima dell'esclusione. Contando come pulite le 137 celle prive di misura, il controllo geometrico passerebbe. Questa ipotesi non è supportata dai fotogrammi.

La verifica riguarda questi tre abbinamenti con intensità accoppiata, mentre il precedente inventario geometrico di IGAPS ricopriva una selezione più ampia di campi. Occorre estendere la misura delle intensità accoppiate ai bordi scoperti prima di usare questa maschera su tutto il campo. DIFFUSE_BACKGROUND/1 e /3 restano aperti.
