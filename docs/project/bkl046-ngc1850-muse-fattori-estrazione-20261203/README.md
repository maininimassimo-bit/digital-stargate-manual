# BKL-046 · NGC 1850, dipendenza dal modello di estrazione MUSE

Sono state valutate tutte le 12 combinazioni tra tre raggi di fit, due valori di beta della PSF Moffat e due gradi del fondo. La griglia riusa esclusivamente i livelli già presenti nei cinque modelli originali. Tutte le combinazioni superano i criteri del fit per entrambe le stelle nelle quattro visite. Il confronto usa il doppio rapporto F673N/F502N della 617 rispetto alla 61, diviso per lo stesso rapporto del 6 febbraio 2021 e calcolato con lo stesso modello. [Confronto originale](../bkl046-ngc1850-muse-visite-estese-20261203/README.md)

| Visita UTC | Variazione nei 12 modelli | Interazione raggio × grado del fondo, in 100 × differenza logaritmica |
| --- | ---: | ---: |
| 7 dicembre 2020 | −7,07% … −1,43% | −3,18 … +3,43 |
| 18 dicembre 2020 | −4,52% … +12,70% | −5,92 … +16,60 |
| 20 dicembre 2020 | +0,90% … +16,74% | −4,21 … +18,64 |

Il segno resta coerente su tutta la griglia il 7 e il 20 dicembre. Il 18 dicembre dipende dalla configurazione. Il cambiamento dovuto al raggio risente del grado del fondo, soprattutto nelle due visite con la dispersione maggiore. L’interazione è la differenza tra due effetti del raggio a grado del fondo diverso, con beta fissato, sul logaritmo del doppio rapporto relativo.

I conteggi dei cinque modelli originali coincidono per le tre visite nuove. Per il riferimento storico lo scarto massimo relativo è 3,04 × 10⁻⁹. Le due esecuzioni del nuovo script hanno prodotto lo stesso JSON. Passare a verifica.py la radice dell’archivio coordinatore, questa directory e i due percorsi dei pacchetti Astropy e SciPy.

Gli intervalli descrivono la sensibilità al modello sugli stessi ritagli e non quantificano la variabilità intrinseca della coppia. Restano aperti la verifica con un riferimento fotometrico indipendente e il confronto nativo. Nessuna prova PixInsight è stata avviata.