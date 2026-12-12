# BKL-046 F656N · Carina TR14 fra i programmi HST 13390 e 17419

Il censimento fissato comprende 898 dataset classificati come scientifici e 221 di calibrazione. Questi ultimi sono dark, bias, tungsten e calibrazioni della Terra, quindi non aggiungono campi stellari indipendenti. [Colonne del catalogo HST MAST](https://archive.stsci.edu/hst/help/quickcol.html)

Fra TR14 e HH 666, due confronti fra i programmi 13390 e 17419 hanno i centri entro 240 secondi d’arco e prodotti FLC pubblici utilizzabili per la verifica geometrica. Sono stati letti gli header di sei esposizioni effettive e conservati gli estratti per entrambi i chip. Sei coppie soddisfano la durata minima di 300 s per posa. Il catalogo Gaia del campo lascia 1.646 candidate dopo la selezione fissata e nessun ID coincide con il catalogo di calibrazione di 30 Doradus. [HST 13390](https://www.stsci.edu/hst-program-info/program/?program=13390) · [HST 17419](https://www.stsci.edu/hst-program-info/program/?program=17419)

| Migliore coppia geometrica icdh01stq / ifag01eyq | Zero point | Profilo | Verifica |
| --- | ---: | ---: | ---: |
| Solo UVIS2 | 7 | 1 | 3 |
| Entrambi i chip, confronto sullo stesso chip | 9 | 3 | 5 |
| Tutti i trasferimenti geometrici, inclusi quelli fra chip | 23 | 16 | 7 |

Nemmeno il conteggio più favorevole raggiunge il criterio di 20 sorgenti per gruppo. I trasferimenti fra chip restano un limite di fattibilità, con calibrazione ancora aperta. Non è stato necessario leggere l’intero payload scientifico né applicare le maschere DQ per escludere queste coppie.

Le seconde esecuzioni hanno usato solo le risposte MAST, Gaia e gli estratti FITS già conservati su H:. Entrambi i rapporti sono risultati identici byte per byte. La copertura degli intervalli resta aperta.