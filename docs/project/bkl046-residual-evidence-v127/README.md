# BKL-046 · Ripetibilità dei centri appaiati in 47 Tucanae

La prova usa tutti i 424 riferimenti Gaia esclusi dal fit e misurabili in entrambe le pose F606W di 47 Tucanae, da 35 e 350 secondi. Trasporta il centro di ciascuna sorgente dalla WCS della posa lunga alla WCS della breve, chip per chip. Non ricalcola i centri e non applica nuove selezioni o correzioni di registrazione.

| Chip | Coppie | Spostamento tra pose, mediana / P90 | Scarto da Gaia nella posa breve, mediana / P90 | Coppie oltre 0,25 px |
|---|---:|---:|---:|---:|
| UVIS1 | 230 | 0,0416 / 0,0730 px | 0,1760 / 0,4509 px | 21 |
| UVIS2 | 194 | 0,0386 / 0,0606 px | 0,1768 / 0,4909 px | 12 |

I residui cartesiani rispetto a Gaia delle due pose sono correlati, con coefficienti tra 0,913 e 0,990. Il trasporto delle coordinate Gaia fra i piani delle due pose incide per meno di 0,000008 px sul confronto. Tutti i 33 casi oltre 0,25 px coincidono con una differenza nel pixel di picco intero registrato. Le coppie sono state mantenute nel rapporto. Il caso di un cambio di picco senza superamento di 0,25 px su UVIS2 è anch'esso conservato.

Le pose condividono visita e puntamento. La correlazione è compatibile con errori condivisi; il confronto non li attribuisce a Gaia, PSF, contaminazione o distorsione. La ripetibilità misura il comportamento differenziale nelle pose disponibili e non certifica la fase subpixel assoluta. Il programma di verifica ricalcola norme, percentili e correlazioni dai vettori archiviati. Il replay riproduce esattamente il rapporto. Zero chiusure scientifiche e zero esecuzioni native.
