# BKL-046 — Trasferimento della maschera ausiliaria da IC 1805 a M8–M20

Su DSG-Shared, le pose FITS originali di M8–M20 sono state rilette dall'archivio su H fisico. Dodici pose allineate producono 27 coppie di misura e nove configurazioni ausiliarie. Ciascuna prova usa sei pose distinte, due per la misura e due per ciascuna differenza ausiliaria. Il confronto mantiene le sette forme già fissate, il segnale di misura a 2 ADU, la soglia e la dilatazione v153, la scala di picchi v154 e la tolleranza del 5% su flusso e forma. Tutti i 189 controlli storici senza maschera mantengono lo stesso esito e lo scarto massimo fra le misure relative è 8,66 × 10⁻¹⁵. Due esecuzioni da ingressi freschi hanno prodotto lo stesso rapporto.

| Picco ausiliario, ADU | M8–M20 con almeno una cella contaminata esclusa | M8–M20 con supporto sufficiente | M8–M20 piano entro 5%, maschera ricalcolata | M8–M20 piano entro 5%, maschera fissata |
| ---: | ---: | ---: | ---: | ---: |
| 2 | 25 | 189 | 0 | 0 |
| 4 | 18 | 189 | 0 | 0 |
| 8 | 46 | 180 | 2 | 0 |
| 16 | 119 | 178 | 1 | 2 |
| 32 | 137 | 162 | 0 | 49 |
| 64 | 137 | 162 | 0 | 54 |
| 128 | 143 | 155 | 0 | 47 |

A 128 ADU il profilo largo centrale non ha celle contaminate escluse in nessun caso in entrambi i campi, 0/27 su M8–M20 e 0/72 su IC 1805. Per il filamento a sinistra tutti i casi perdono il supporto richiesto in entrambe le campagne, 27/27 e 72/72. Con il piano e la maschera ricalcolata, a 128 ADU passano 0/189 casi su M8–M20 e 16/504 su IC 1805. La quota di casi entro tolleranza con la maschera fissata dopo l'iniezione scende su M8–M20 da 54/189 a 64 ADU a 47/189 a 128 ADU. Aumentare il picco ausiliario può quindi ridurre la capacità di misurare il profilo anche quando cresce il numero di esclusioni.

Le prove condividono pose all'interno di ciascun campo. I conteggi sono descrittivi e i valori ADU appartengono ai rispettivi strumenti. La maschera fissata usa le differenze ausiliarie dopo l'iniezione. Per valutare la conservazione del segnale reale resta da misurare una maschera derivata da osservazioni ottiche indipendenti e da collaudare il comportamento nativo con PixInsight. Zero chiusure scientifiche e zero avvii di PixInsight.

Il replay usa `trasferisci.py` con Python in modalità `-I -S -B` e un prefisso cache vuoto. Argomenti nell'ordine: directory di output con il protocollo, archivio originario M8–M20, directory con i due riferimenti storici, directory algoritmo e directory delle librerie. I tre ingressi condivisi con la prova di IC 1805 sono fissati nel protocollo, con le librerie già custodite nel fascicolo v154.

[Replay IC 1805](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/1d0b2434829a1c865a4fb88a758c502a0d138a2b)

Rapporto SHA-256 `4389df9271ce92333974c925852eb0848a07e5d9606c25aa843a51b976632cc8`. Il fascicolo `BKL046-M8-M20-trasferimento-v154-v1.zip` è stato riletto e verificato su H fisico. SHA-256 del fascicolo `4c326398459d2bda53957949723f05c21e413e0805123726e33e1d5d1a075674`.
