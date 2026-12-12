# BKL-046 · NGC 6341 · Effetto dei rifiuti sulla ripetibilità PSF

Il campione di verifica nelle tessere dispari contiene 983 candidati. Ci sono 736 rapporti di flusso misurabili, 242 rifiuti al centroide della posa lunga e 5 per supporto o saturazione. Il denominatore riguarda la coorte già selezionata e non misura la completezza dell'intero campo.

Con una soglia descrittiva del 5% sullo scarto assoluto del rapporto di flussi normalizzato alla durata, con PSF locale passano 658 misure con MoffatPoint fisso e 679 con il selettore per residuo. Si guadagnano 28 coppie e se ne perdono 7. Conteggiando anche i rifiuti nel denominatore, la differenza favorevole osservata è di 21 su 983. Senza ipotesi sui rifiuti, la differenza ipotetica va da −23,0 a +27,3 punti percentuali. Con la PSF trasferita passano 508 misure con il modello fisso e 506 con il selettore. Per entrambe le sagome il P90 di coorte non ha un limite superiore finito deducibile dai dati disponibili.

Il rapporto riporta anche le soglie descrittive del 2% e 10%. I limiti assumono soltanto che un rifiuto possa superare o meno ciascuna soglia. Nessuna prova nativa nuova, nessuna chiusura scientifica. Le ripetizioni hanno prodotto rapporti byte per byte identici.

Per riprodurre, passare a verifica.py il JSON di verifica del campo, il rapporto del selettore per residuo e un percorso nuovo. Le impronte dei due ingressi sono fissate nello script. [Controllo precedente](../psf-residuo-selettore-20261203/README.md)
