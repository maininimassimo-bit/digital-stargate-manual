# BKL-046 · Sensibilità spaziale del contrasto DeMCELS a 30 Doradus

I 44 casi del confronto precedente condividono 22 maschere geometriche nella posizione MUSE [224,288]. Per ciascuna tessera ho escluso a turno un quadrante dall'apertura, dall'anello di fondo oppure da entrambi. Ogni confronto usa gli stessi pixel per N662, N662 meno r, le ricostruzioni con la formula 6 e il prodotto pubblicato. Il supporto minimo dopo l'esclusione è di 261 punti in apertura e 435 in anello.

| Regione perturbata | Tessera | Contrasto pubblicato negativo | Segni riprodotti con [S II] a 60 s | Errore mediano con [S II] a 60 s |
| --- | --- | ---: | ---: | ---: |
| Apertura | T09 | 86/176 | 174/176 | 3,57 DN |
| Apertura | T08 | 156/176 | 174/176 | 18,02 DN |
| Anello | T09 | 88/176 | 176/176 | 8,79 DN |
| Anello | T08 | 154/176 | 176/176 | 14,55 DN |
| Apertura e anello | T09 | 132/176 | 176/176 | 6,73 DN |
| Apertura e anello | T08 | 154/176 | 176/176 | 19,39 DN |

Il contrasto negativo ottenuto con l'apertura e l'anello completi dipende dalla regione inclusa. La formula riproduce 1052 segni su 1056 con entrambe le esposizioni [S II]. Le discordanze con [S II] a 60 s si riducono a due maschere dopo la deduplicazione e riguardano contrasti pubblicati di +1,04 e −1,57 DN.

Il test misura la sensibilità alla scelta della regione. Le perturbazioni riusano immagini e pixel, quindi i conteggi sono descrittivi. Restano da qualificare la PSF, la scala fotometrica fisica e la propagazione delle incertezze. PixInsight è rimasto chiuso.

Per riprodurre, usare `verifica.py` con una cartella di uscita priva di `riscontro.json`, il runtime Python con NumPy e Astropy, la cartella dei pacchetti SciPy e la radice dell'archivio coordinatore. Il verificatore controlla le impronte del confronto precedente, del suo report e dell'inventario N673.
