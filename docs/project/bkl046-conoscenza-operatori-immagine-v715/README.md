# BKL-046 · Originali sugli operatori d'immagine v715

Il lotto ripristina 26 rapporti della conoscenza storica v1.146. Le impronte sono verificate contro la capsula e l'inventario v590. Sono conservati i risultati, i fallimenti e i limiti delle prove. [Impronte](impronte.json)

| Ordinali | Evidenza preservata | Limite |
| --- | --- | --- |
| 90–93 | Morfologia su PSF sintetiche con e senza rumore, con confronto della risposta al bordo | I risultati dipendono da profili, strutture ed esperimenti fissati. Le chiamate sullo stesso campo non contano come realizzazioni indipendenti. |
| 95–99 | Ricampionamento, rumore, metadati, rifiuto delle anteprime e differenze fra gamma di potenza e sRGB | Due casi di gamma su valori fuori intervallo producono campioni non finiti pur completando il processo. Le prove non stabiliscono accuratezza WCS o validità su tutti i formati. |
| 100–104 | Istogrammi, ordine dei canali, estremi degeneri e riproduzione isolata degli archivi | La riproduzione rilegge uscite native conservate. Non costituisce una nuova prova PixInsight. |
| 105–115 | Curve, spline, ordine RGB e alpha, transfer function, quantizzazione, componenti Lab e maschere | I risultati riguardano palette, spazi, formati e rami osservati. Sono conservati anche i fallimenti di discriminazione e di effetto della componente. |
| 116 | Riconciliazione delle schede di processo con il file di conoscenza di riferimento | Il controllo riguarda le 125 schede incorporate, non l'intera matrice dei requisiti. |

Per riprodurre le copie eseguire estrai.py con la capsula, l'inventario e una directory vuota. Nessuna prova nativa nuova e nessuna chiusura scientifica. [Lotto v714](../bkl046-conoscenza-colore-hdr-v714/README.md)