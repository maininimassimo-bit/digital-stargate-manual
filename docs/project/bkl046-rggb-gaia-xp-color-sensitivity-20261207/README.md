# BKL-046 · Sensibilità del confronto cromatico Gaia XP alle stelle e ai settori

Il banco ricalcola i colori B−R sui mosaici e riproduce esattamente il precedente rapporto Gaia XP. Mantiene identità, modelli ottici, aperture comuni e separazione tra le stelle usate per lo zero e quelle usate per la verifica. Misura il cambiamento del P90 del residuo assoluto dopo l'esclusione, a turno, di una stella di verifica, di una stella di stima o di un intero settore del rivelatore da entrambe le coorti. Lo zero viene ricalcolato soltanto sulle stelle di stima rimaste in calibrazione A. Si confrontano uno zero condiviso ancorato al CFA e zeri specifici dei due metodi. La soglia minima è cinque stelle per coorte.

| Campo | Esclusione | Confronti favorevoli al debayer, per modello ottico e calibrazione, con zero condiviso |
| --- | --- | ---: |
| M8–M20 | Una stella di verifica | 16/16 |
| M8–M20 | Una stella di stima | 16/16 |
| M8–M20 | Un settore | 7/8 |
| IC 1805 | Una stella di verifica | 0/8 |
| IC 1805 | Una stella di stima | 0/12 |
| IC 1805 | Un settore | 0/12 |

In M8–M20 la rimozione del settore 14 lascia 11 delle 16 stelle di verifica e inverte la preferenza in entrambe le calibrazioni e per entrambi i modelli di risposta. Anche la prova con zeri specifici inverte il risultato quando si esclude questo settore. Con zero condiviso, in quella configurazione il P90 del debayer supera quello CFA di 0,0038–0,0080 mag. In IC 1805, le esclusioni non invertono il confronto con zero condiviso. Le esclusioni condividono stelle e spettri. Gli intervalli nel rapporto descrivono sensibilità al campione e non stimano la copertura di un intervallo di confidenza. Restano aperti la risposta assoluta della camera, l'estensione a campioni indipendenti e il confronto nativo.

Riproduzione con Python 3.12. Passare a `sensibilita-gaia.py` la radice con i banchi verificati, la directory del runtime scientifico, la directory delle DLL e un nuovo percorso JSON. Due esecuzioni hanno prodotto lo stesso SHA-256 8bdad49ef3f6af81188ea27cb1a0510b04f950e27d44c2873ebd6610608255ab. PixInsight è rimasto chiuso.
