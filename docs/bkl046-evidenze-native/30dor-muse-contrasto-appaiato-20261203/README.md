# BKL-046 · Intersezione fra spettri MUSE e tre strumenti a 30 Doradus

Il calcolo riproduce il supporto delle 22 combinazioni WFPC2/WFC3/DeMCELS ammesse senza sfocatura nella posizione MUSE [224,288]. Aggiunge per ciascun punto lo spettro del cubo ESO con DATA finito e STAT finito e positivo nei canali utili. I canali con continuo sottratto sono ripiegati nelle passabande nominali di WFPC2 e WFC3 alle date delle pose e nella passabanda nominale N662. L'ammissione del confronto conserva il requisito del 50% di supporto sia in apertura sia in anello.

| Raggio | Combinazioni prima di aggiungere MUSE | Supporto in apertura | Supporto in anello | Combinazioni dopo MUSE |
| --- | ---: | ---: | ---: | ---: |
| 3″ | 11 | 51,9–52,4% | 21,3–22,3% | 0 |
| 5″ | 11 | 39,0–41,8% | 21,3–22,3% | 0 |

Il supporto dell'anello è insufficiente in tutti i casi. La verifica non fornisce quindi una predizione confrontabile del segno del contrasto con i dati archiviati. La PSF resta da qualificare e nessun confronto sotto soglia è stato promosso. Nessuna prova PixInsight.

Per riprodurre usare confronta.py con una cartella di uscita, il runtime Python con NumPy e Astropy, la cartella dei pacchetti SciPy e la radice dell'archivio coordinatore.
