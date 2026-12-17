# BKL-046 · trasferimento della scelta PSF tra due stelle WFC3

Ho scelto il modello sulle visite di una stella standard e l'ho valutato sulle visite dell'altra, a banda e chip fissati. La prova riusa i modelli già adattati alle esposizioni. Trasferisce la scelta della famiglia di modello, non i suoi coefficienti. I due endpoint sono il residuo L2 sui pixel delle ali e l'errore del flusso integrato delle ali.

Sul chip 1 si possono valutare tre bande in entrambe le direzioni. Scegliendo soltanto in base a L2, il modello trasferito riduce L2 in tutti i sei confronti, ma in due peggiora il flusso integrato. La regola congiunta sceglie l'ePSF a fuoco variabile in F438W e F814W, con riduzione di entrambi gli errori mediani in tutte e quattro le celle. In F814W una visita per stella non migliora su entrambi gli endpoint. La regola si astiene in F606W perché il campo di addestramento non offre un modello migliore del circolare su entrambi. Sul chip 2 manca una seconda stella compatibile e tre celle restano senza stima.

Il fascicolo conserva le scelte, le astensioni e i rapporti d'errore per visita. Le 44 esposizioni e 11.604 misure sono quelle archiviate in v124, da due sole stelle standard. Restano aperte generalizzazione a nuove visite e campi, incertezza assoluta e prova nativa.
