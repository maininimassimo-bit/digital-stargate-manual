# BKL-046 · NGC 1850, controllo spettrale F673N/F656N fra le visite

Il confronto usa i tre controlli più vicini alla sorgente 617 per magnitudine G tra quelli con copertura nel continuo in tutte e quattro le visite. Per ciascuno sono stati scaricati da ESO 4 ritagli spettrali MUSE. I 12 FITS sono verificati per SHA-256 e associati agli stessi tempi di osservazione dei ritagli della coppia 617/61. L’estrazione riusa i cinque modelli fissati e la stessa risposta delle bande. [Archivio ESO e ritagli SODA](https://www.eso.org/cms/eso-data/programmatic-access.html)

Per ciascuna visita di dicembre e per ogni modello si misura la variazione del colore rispetto al 6 febbraio 2021. Lo scarto in logaritmo della coppia 617/61 è confrontato con la maggiore differenza assoluta fra due delle tre stelle di controllo. Tutte le stelle sono utilizzabili in tutti e 15 i confronti.

| Visita | Scarto F673N/F656N della coppia 617/61 sui cinque modelli | Modelli con lo scarto della coppia oltre tutte le coppie di controllo |
| --- | ---: | ---: |
| 7 dicembre 2020 | −7,55% … −3,33% | 1/5 |
| 18 dicembre 2020 | −8,96% … −4,67% | 0/5 |
| 20 dicembre 2020 | −6,15% … −3,05% | 0/5 |

Con due sole stelle di controllo, escludendo la più debole, lo scarto 617/61 supera la differenza di controllo in 2/5, 1/5 e 1/5 modelli rispettivamente. La coppia resta negativa in tutti i modelli, mentre in questo campione la sua ampiezza raramente supera le differenze osservate fra i controlli. Le stelle differiscono dalla 617 per luminosità e possono avere risposte e contaminazioni diverse. Il calcolo non attribuisce l’effetto alla calibrazione o a una specifica sorgente e non fornisce una significatività statistica.

I FITS originali dei ritagli e le relative impronte sono salvati su H. Due esecuzioni hanno prodotto lo stesso rapporto. Per ripetere, passare a misura.py la radice dell’archivio coordinatore, questa directory, i percorsi dei pacchetti Astropy/NumPy e SciPy e un output nuovo. Resta necessario uno spettro indipendente della 617. Nessuna prova PixInsight è stata eseguita.

[Selezione dei controlli](../bkl046-ngc1850-muse-frontiera-controlli-20261204/README.md)
