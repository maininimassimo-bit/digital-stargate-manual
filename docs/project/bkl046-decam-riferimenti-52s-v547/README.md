# Riferimenti DECam da 52 secondi per la saturazione

Lo screening WCS ha interrogato le estensioni dei 45 prodotti catalogati. Tutti hanno almeno una sovrapposizione approssimata con i pixel DQ 3 delle pose da 75 secondi. Prima di leggere i dati dei candidati sono state scelte tre coppie prodotto-CCD, una per programma, ordinando per numero di corrispondenze geometriche. Per tutte è emerso S24. Verifica e replica usano gli estratti SCI e DQ corrispondenti e il WCS FITS completo.

Per la posa lunga c4d_210309_091435 risultano rispettivamente 8.430, 7.905 e 1.893 occorrenze con dischi interamente DQ-zero di raggio 8 pixel nelle tre acquisizioni da 52 s. Questi sono conteggi di pixel, non di sorgenti distinte, e possono ripetersi tra riferimenti. Una corrispondenza DQ-zero su un disco centrato su un pixel saturo della posa lunga non certifica ancora completezza dell'apertura di una stella, fondo, PSF o ripetibilità fotometrica. La separazione delle sorgenti e la verifica del flusso restano aperte.

Due esecuzioni del controllo WCS e due del controllo FITS hanno prodotto esiti identici. Nessuna prova nativa con PixInsight.
