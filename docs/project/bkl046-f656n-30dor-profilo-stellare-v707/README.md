# BKL-046 · Fotometria con profilo stellare F656N v707

Si confrontano le aperture frazionarie v704 con un fit d'ampiezza usando profili ellittici gaussiano e Moffat con esponente 2,5. Si usano gli stessi pixel nel disco da tre pixel e lo stesso fondo piano. I profili sono integrati su ciascun pixel con una griglia 4 × 4. La forma è stimata separatamente per esposizione, con perdita robusta, su 63 e 62 stelle comuni appartenenti soltanto ai blocchi riservati alla calibrazione. Il centroide resta quello misurato nel test di riferimento. Lo zero point di ogni metodo viene stimato su una terza partizione, disgiunta dal fit di forma e dalla verifica.

| Coppia | Estrazione | Copertura diagonale | Mediana | P90 assoluto |
| --- | --- | ---: | ---: | ---: |
| 20 / 27 ottobre | Apertura | 42/87 | 0,0441 | 0,377 |
| 20 / 27 ottobre | Gauss | 55/87 | 0,0323 | 0,204 |
| 20 / 27 ottobre | Moffat | 53/87 | 0,0244 | 0,186 |
| 22 / 26 ottobre | Apertura | 52/89 | 0,0374 | 0,265 |
| 22 / 26 ottobre | Gauss | 65/89 | 0,0237 | 0,101 |
| 22 / 26 ottobre | Moffat | 65/89 | 0,0211 | 0,107 |

Mediana e P90 sono metriche sui residui assoluti in log-flusso. Il metodo usa gli stessi campioni ammissibili per le tre estrazioni. Il fit d'ampiezza è pesata per ERR del nucleo; la varianza riportata propaga anche i pesi del fondo annullato. È condizionata alla forma e al centroide stimati e non include la loro incertezza.

Entrambi i profili riducono la dispersione rispetto alle aperture a parità di stelle e fondo. Migliorano anche la copertura diagonale, che resta al massimo del 73,0%. Il test mostra un effetto importante della strategia di pesatura nella scena di 30 Doradus. Non dimostra che la PSF sia l'unica causa, né che il fit produca flusso assoluto accurato. La forma è globale per ciascuna posa e richiede una verifica su altre visite, inclusa l'incertezza della forma e la risposta alla scena affollata.

Eseguire profili.py con la radice dell'archivio BKL-046 e il percorso dei pacchetti Python NumPy, Astropy e SciPy. I FITS, la mappa di area, la selezione Gaia e i rapporti precedenti sono verificati da SHA-256. Due esecuzioni hanno prodotto JSON identici. Nessuna prova nativa PixInsight e nessuna chiusura scientifica BKL-046. [Riferimento v704](../bkl046-f656n-30dor-apertura-frazionaria-v704/README.md)
