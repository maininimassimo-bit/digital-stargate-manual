# Trasferibilità storica dei profili flat BKL-051 F06

Il test rilegge 16 flat e 20 dark storici e conserva le otto coppie flat fissate nel dossier di settembre. Per ogni filtro usa il profilo differenziale di una coppia come previsione diretta per l'altra, in entrambe le direzioni, senza stime sulla coppia di verifica. Confronta il residuo RMS sulle 16 tessere con la previsione senza variazione spaziale. Ciascuna delle 120 assegnazioni di controllo usa quattro dark distinti e ne lascia fuori uno. Le assegnazioni riusano lo stesso archivio.

| Filtro | RMS dei profili nominali, ppm | RMS del residuo di trasferimento, ppm | Assegnazioni migliori in entrambe le direzioni |
| --- | ---: | ---: | ---: |
| Blu | 44,4 e 44,6 | 54,6 | 2/120 |
| Green | 32,7 e 38,1 | 53,4 | 0/120 |
| L-Pro | 47,6 e 28,2 | 60,4 | 0/120 |
| Red | 45,5 e 30,4 | 56,3 | 2/120 |

La previsione senza variazione spaziale ha un residuo minore in entrambe le direzioni per tutte e quattro le assegnazioni nominali, una per filtro. Il risultato circoscrive la trasferibilità del profilo storico fra queste coppie. Non attribuisce la causa al pannello, al sensore o ai dark, e non costituisce una calibrazione con monitor o una qualifica per l'ammissione R4.

Per riprodurre usare i dossier F06 di settembre sullo stesso storage e passare a trasferisci.py la radice e un file di uscita nuovo. Le due esecuzioni rileggono i file originali e producono lo stesso SHA-256 a0a2845825775faca8b769af2464a394d60fa6c847e5a06221a6ed48d3cd5c5d.
