# BKL-046 · Contributo dei flag misti nei conteggi delle scie

Il calcolo riproduce la geometria dei quattro componenti di saturazione [tracciati sul chip intero](../go9433-scie-chip-intero-20261203/). In ciascuna riga sottrae la mediana dei pixel DQ zero sui due fianchi e applica la PAM. Confronta la somma dei conteggi registrati per i pixel con solo DQ 256 con la somma che include anche i pixel con altri bit.

Con fianchi distanti 10 pixel tutti e quattro i casi hanno un fondo misurabile. I pixel con flag misti rappresentano circa l'11–14% dei conteggi corretti per fondo e PAM all'interno dei componenti con bit 256. Con fianchi a 7 pixel due casi non hanno sufficiente copertura pulita nelle righe della scia. Il rapporto conserva questi rifiuti.

Le somme sono diagnostiche e includono conteggi da pixel saturi. Non stimano il flusso stellare recuperato e non convalidano l'accettazione dei flag misti. Il calcolo richiede la directory di uscita, la radice dell'archivio fisico e il runtime Astropy/NumPy. Nessuna prova nativa eseguita.
