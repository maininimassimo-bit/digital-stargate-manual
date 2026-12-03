# BKL-046 · Unione dei campi MUSE A826 e C450 a 30 Doradus

La verifica rilegge A826, il ritaglio C450 e le maschere già riprodotte per WFPC2, WFC3 e DeMCELS. Mantiene identici i punti e i criteri di qualità. C450 è aggiunto come possibile sorgente di copertura, senza sostituire i campioni validi di A826 o cambiare la soglia.

| Raggio | Apertura con A826 e C450 | Anello con A826 | Anello con A826 e C450 | Casi sufficienti |
| --- | ---: | ---: | ---: | ---: |
| 3″ | 51,9–52,4% | 21,3–22,3% | 39,8–41,2% | 0/11 |
| 5″ | 45,2–48,1% | 21,3–22,3% | 39,8–41,2% | 0/11 |

Nell'area sovrapposta e dopo sottrazione del continuo, il rapporto puntuale dei segnali positivi C450/A826 per Hα ha mediana 0,264 e percentili 10–90 pari a 0,069–0,641. Per le righe [N II] le mediane sono 0,260 e 0,247. Queste distribuzioni descrivono i campioni osservati, con la stessa unità nei FITS. Non verificano una scala fotometrica comune e non tengono conto di PSF o covarianza spaziale.

Il campo C450 aggiunge supporto misurabile ma l'anello resta sotto la soglia del 50% in ogni caso. Nessun contrasto scientifico è stato prodotto su supporto insufficiente. Nessuna prova PixInsight.

Per riprodurre usare verifica.py con cartella di uscita, runtime con NumPy e Astropy, cartella dei pacchetti SciPy e radice dell'archivio coordinatore.
