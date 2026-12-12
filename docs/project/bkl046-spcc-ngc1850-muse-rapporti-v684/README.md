# BKL-046 · NGC 1850 · colori differenziali MUSE, HST e Gaia XP v684

Confronto offline per la coppia Gaia DR3 4661271076597871488 / 4661271072268077952, le due stelle coperte dal cubo ESO MUSE dopo la registrazione v683. Il valore per banda è il colore della prima stella diviso per lo stesso colore della seconda. Ogni colore usa F656N come denominatore. Il riferimento precedente 4661271076629345152 è fuori dalla copertura del cubo utilizzato.

| Colore | Gaia XP | HST dopo correzione | MUSE | HST/MUSE − 1 |
| --- | ---: | ---: | ---: | ---: |
| F502N/F656N | 0,8096 | 0,8986–0,9110 | 0,9188–0,9268 | −3,04% … −0,84% |
| F673N/F656N | 0,9712 | 1,0270–1,0397 | 1,0862–1,1087 | −7,37% … −4,29% |

L'aggiunta di MUSE riduce lo scarto per F502N/F656N. Per F673N/F656N il colore MUSE supera HST in tutto l'intervallo e cresce con il raggio. I dati sono compatibili con una componente spettrale negli scarti rispetto a XP, ma il secondo colore resta sensibile all'estrazione. Campo affollato, PSF dipendente dalla lunghezza d'onda ed epoche diverse limitano l'attribuzione causale. Gli intervalli riassumono le configurazioni esplorate, senza interpretazione come intervalli di confidenza.

## Metodo e riproduzione

- I due FITS v683 sono ricentrati alle coordinate osservate del cubo e verificati con SHA-256 prima della lettura.
- La fotometria MUSE usa aperture da 0,4″, 0,6″ e 0,8″. Il fondo è la mediana dell'anello per lunghezza d'onda. Ogni campione in apertura deve avere flusso e varianza finiti e varianza positiva. Almeno l'80% dei pixel del fondo deve soddisfare lo stesso criterio.
- L'integrazione usa le risposte WFC3 UVIS2 e la ponderazione fotonica λT. Si converte aria → vuoto preservando il flusso tramite il Jacobiano. Si integra sulla griglia unione degli spettri e delle risposte, senza colmare campioni invalidi. Occorrono flusso positivo e almeno il 99,5% del peso della risposta coperto in ogni banda. L'anello più esterno, 1,65″–2,15″, fallisce per una stella nelle bande rosse e compare nel JSON come inammissibile. Restano sei configurazioni comuni con gli anelli 1,05″–1,50″ e 1,15″–1,65″.
- HST usa l'apertura a 3 pixel e i dodici scenari pixel-based v681, accoppiati per padding e rumore. Lo scarto HST/MUSE usa gli estremi di tutte le coppie delle configurazioni ammissibili. Il valore Gaia usa v668.
- Eseguire confronta.py con la radice dell'archivio BKL-046 e il percorso dei pacchetti Python NumPy e Astropy. Gli ingressi sono identificati nello script e nel JSON. Due esecuzioni hanno dato lo stesso output byte per byte.

Il risultato restringe il problema a regime, banda e coppia specifici. Restano da qualificare la fotometria in campo affollato con un'estrazione a PSF o uno spettro indipendente e il riferimento con copertura comune. Nessuna chiusura scientifica BKL-046.

[Archivio ESO e accesso SODA](https://www.eso.org/cms/eso-data/programmatic-access.html)
