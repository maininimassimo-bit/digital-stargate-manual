# BKL-046 · Risposta F656N di WFPC2 e WFC3 alle righe MUSE

Il modello precedente è stato esteso alle due pose WFPC2 del programma 8163 usando le curve nominali SVO per PC1 e WF4 e la curva STScI UVIS2. Si propagano i flussi delle righe di Hα e [N II] già misurati in cinque zone MUSE, le velocità geocentriche delle pose e scenari di ±8 km/s per HST. Le due curve WFPC2 sono scenari per la risposta strumentale. La risposta di ciascun pixel in uso richiede la qualifica del relativo chip. [Profili WFPC2](https://svo2.cab.inta-csic.es/theory/fps/index.php?asttype=&gname=HST&mode=browse) · [STScI WFC3](https://www.stsci.edu/hst/instrumentation/wfc3/performance/throughputs)

Dopo la normalizzazione a Hα puro, il contributo differenziale [N II] di WFPC2 rispetto a WFC3 è compreso fra −2,21% e −0,12% nelle 80 valutazioni centrali e fra −2,69% e −0,09% negli scenari considerati. Queste valutazioni riusano cinque zone e le stesse pose. Gli estremi descrivono scenari e non sono intervalli statistici.

Il fit MUSE Hα è fallito nella posizione [224,288], l'unica con supporto sufficiente per il confronto a tre strumenti. Il riscontro documenta quindi la sensibilità in altre cinque zone. Per attribuire il disaccordo osservato serve una misura Hα valida nella zona comune e resta da qualificare la PSF. Nessuna prova nativa.

Per riprodurre usare confronta.py con la cartella dei profili, il runtime Python con Astropy e NumPy e la radice dell'archivio coordinatore.
