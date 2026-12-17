# BKL-046 — Sensibilita' della PSF al limite di ricerca del centro su GD153

Ho rigiocato il test sulle stesse 20 pose, sugli stessi pixel di stima e sulle stesse ali tenute fuori dal fit. L'unica variazione e' la griglia del centro, estesa da ±0,5 a ±1,5 pixel con passo invariato di 0,25 pixel. Il replay della griglia stretta recupera le predizioni originarie. Per tutti i 40 fit la funzione obiettivo della griglia estesa non aumenta.

Nessun fit nella griglia estesa seleziona un centro fuori dalla griglia precedente. Tutte le predizioni coincidono byte per byte. In F438W l'errore mediano assoluto sulle ali resta vicino all'80% e quello del flusso totale rispetto a CALSPEC vicino al 20%. L'estensione provata non spiega le discrepanze.

Ho confrontato anche le coordinate misurate d'archivio con la proiezione Gaia gia' disponibile. Le distanze vanno da 6,70 a 78,19 px, con mediana 77,22 px. Il confronto documenta il disallineamento della proiezione Gaia/WCS in questo campione. Per un riferimento subpixel occorre collegare il catalogo al rivelatore con una soluzione astrometrica qualificata.

Il risultato suggerisce di confrontare la PSF empirica e il comportamento delle ali usando gli stessi pixel esclusi. Rimane da qualificare il centro con un riferimento indipendente. PSF_PIXEL/1, PSF_PIXEL/2 e FILTER_COLOR/3 restano aperti. Nessuna esecuzione nativa.
