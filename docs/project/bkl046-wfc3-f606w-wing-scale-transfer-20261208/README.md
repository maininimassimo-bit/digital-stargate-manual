# BKL-046, trasferimento della scala delle ali PSF F606W tra 47 Tuc e LMC

Il controllo ricalcola il FLC di 47 Tuc e le sei pose archiviate di LMC-FIELD-1. I sette rapporti di partenza coincidono byte per byte con quelli conservati. La selezione, la maschera, il fondo, il fit entro 4 pixel e il supporto di misura fra 4 e 10 pixel restano fissati dalla procedura di partenza. Sono valutati 16 picchi in 47 Tuc e sei in LMC.

Per ciascuna direzione si stima un unico moltiplicatore positivo per modello, come esponenziale della mediana del logaritmo del rapporto tra flusso osservato e predetto nelle ali del campo di taratura. I moltiplicatori del modello a fuoco variabile sono 1,384 da 47 Tuc verso LMC e 1,372 nella direzione inversa. Nel campo riservato si ricalcolano sia il flusso integrato sia il residuo L2 dei pixel sulle medesime ali.

| Campo riservato | Errore mediano di flusso, ePSF prima e dopo | Errore mediano del circolare senza correzione | Picchi in cui l'ePSF corretto migliora entrambi gli esiti rispetto al circolare senza correzione |
| --- | ---: | ---: | ---: |
| LMC | 27,10% → 6,30% | 3,77% | 2 su 6 |
| 47 Tuc | 27,71% → 5,36% | 4,26% | 5 su 16 |

La correzione del flusso della PSF a fuoco variabile peggiora il suo L2 mediano su LMC, da 0,354 a 0,430, e lo migliora su 47 Tuc, da 0,344 a 0,310. In entrambe le direzioni resta un compromesso fra accuratezza del flusso integrato e descrizione dei singoli pixel. I picchi condividono la visita e la calibrazione del proprio campo. Il confronto fotografa due soli campi. La generalizzazione e la prova nativa restano aperte.

Per riprodurre usare misura.py con la radice dei fascicoli WFC3, la radice degli ZIP storici, il runtime NumPy 2.3.5 e Astropy 7.2.0 e una nuova directory di uscita. Il programma usa FLC, mappe d'area e gli altri ingressi vincolati dai fascicoli storici WFC3-47Tuc-F606W-PSF-ali-v1 e WFC3-LMC-F606W-PSF-v1. Tre esempi verificano il calcolo dai momenti confrontandolo con i residui espliciti.
