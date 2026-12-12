# BKL-046 · Risposta al profilo empirico Hα nella zona comune di 30 Doradus

Il calcolo pesa i canali MUSE dopo la sottrazione del continuo di [224,288], senza ricostruire la forma di Hα con una gaussiana. Conserva il segno dei residui e usa tre finestre fissate, tre scenari di velocità dell'osservatore e i profili strumentali già archiviati. Le righe [N II] sono inserite separatamente con i flussi e le velocità del fit MUSE. [STScI WFC3](https://www.stsci.edu/hst/instrumentation/wfc3/performance/throughputs) · [Profili WFPC2](https://svo2.cab.inta-csic.es/theory/fps/index.php?asttype=&gname=HST&mode=browse)

| Passabanda | Risposta Hα rispetto a riga singola allo stesso centro | [N II] in percentuale di Hα pesato |
| --- | ---: | ---: |
| WFPC2 F656N PC1 o WF4 | 100,37–100,47% | 3,06–3,77% |
| WFC3 UVIS2 F656N | 65,01–73,46% | 6,64–8,49% |
| DECam N662 | 99,96–99,98% | 12,26–15,11% |

I 90 casi sono scenari condizionati allo spettro misurato e riusano le stesse pose e gli stessi canali. Il rapporto Hα confronta il peso del profilo empirico con quello di una riga di uguale flusso al centro previsto dalla velocità locale di [N II] 6583. La differenza stimata in WFC3 rende inadeguata, su questo spettro, l'approssimazione di Hα come riga singola. Il calcolo non associa il minimo centrale a una causa fisica e non predice il contrasto di apertura meno anello nelle tre immagini. Per quel confronto servono spettri sulle stesse regioni e una PSF qualificata. Nessuna prova PixInsight.

Per riprodurre usare confronta.py con cartella di uscita, runtime con NumPy e Astropy e radice dell'archivio coordinatore.
