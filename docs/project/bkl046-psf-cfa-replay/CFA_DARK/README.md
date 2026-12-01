# BKL-046. Effetto della maschera e del rumore dark sulla copertura Bayer IC 1805

Per le 72 sorgenti e le due metà già fissate troviamo i pixel fisici più vicini di ogni parità, a partire dal blocco 2×2 del riferimento e dagli spostamenti misurati. Il calcolo senza maschera riproduce i valori geometrici di ciascuna stella e metà. Si leggono 18.179 pixel distinti da 17 dark a ISO 800 e 60 s. L'offset di ciascuna posa e parità viene stimato dalle strisce mascherate. Nove dark stimano quali pixel escludere e il peso inverso alla varianza entro i limiti fissati. Otto dark separati verificano la stabilità del criterio.

| Deposito | Geometria | Con esclusioni dark | Con esclusioni e peso inverso alla varianza |
|---|---:|---:|---:|
| 1,00 px | 72/72 | 72/72 | 63/72 |
| 0,70 px | 63/72 | 61/72 | 42/72 |

Il numero indica le stelle con almeno due contributi effettivi in tutte le celle di entrambe le metà. Nessuna cella rimane priva di contributi. Il peso di varianza concentra il contributo di alcune pose anche quando la copertura geometrica resta completa. Solo 179 dei 441 pixel esclusi nel gruppo di stima sono esclusi anche negli otto dark separati. Le mediane del rumore nei dark separati differiscono poco tra quartili di rumore del gruppo di stima. I quartili di uguale numerosità risolvono le parità di valore secondo l'ordine delle coordinate.

I pesi trattano solo la dispersione nei dark. La prova lascia aperti il rumore fotonico, l'incertezza dei flat, la dipendenza dalla temperatura e i pesi applicati da PixInsight. La stabilità osservata delle esclusioni è insufficiente per usare questa maschera come catalogo definitivo di difetti. Nessun master salvato, nessuna prova PixInsight e nessuna chiusura scientifica.

Riproduzione su DSG-Shared con Python 3.12, NumPy 2.3.5, rawpy 0.25.1 / LibRaw 0.21.4 e Microsoft.VCLibs.140.00.UWPDesktop x64. Passare a misura.py, nell'ordine, protocollo.json, lo ZIP BKL046-IC1805-pesi-residui-misurati-v1, la cartella BKL046-CFA-IC1805-v1, riscontro.json di BKL046-CFA-IC1805-stelle-v1, rawpy-wheel e la directory UWPDesktop, le dipendenze BKL046-ACS-WFC-runtime-7.2.0 e un nuovo percorso di rapporto. Impostare OPENBLAS_NUM_THREADS=1. I due rapporti finali coincidono byte per byte.
