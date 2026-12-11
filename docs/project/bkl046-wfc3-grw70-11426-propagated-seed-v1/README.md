# BKL-046 · Posizione Gaia propagata nelle visite WFC3 GRW+70°5824 del programma 11426

Ho ricalcolato il centro iniziale delle 78 pose con seme WCS disponibile. Uso la stessa sorgente Gaia fissata per il programma 11907, il moto spaziale fino al punto medio dell’esposizione e la parallasse geometrica rispetto al geocentro. Mantengo chip, dither, limite temporale, PAM, qualità dei pixel e aperture. Nessun riallineamento astrometrico sul campo entra nel calcolo. [Propagazione Astropy](https://docs.astropy.org/en/stable/api/astropy.coordinates.SkyCoord.html) · [Protocollo](protocollo.json)

Lo spostamento rispetto alle coordinate di intestazione è compreso fra 41,67 e 42,94 pixel, con mediana 42,17. La fotometria con seme Gaia diretto ammette 16 pose contro le 12 precedenti. Nei 22 gruppi confrontabili il numero di picchi candidati ammessi dal metodo fra bande passa da zero a 12. Con la centratura da due bande, due triplette superano i controlli a entrambi i raggi. Sono due dither della stessa visita UVIS1 iaau61. [Riscontro](riscontro.json)

Applicando la correzione congelata del programma 11907 alla media dei due dither, lo scarto F438W−F606W passa da 6,27 a 7,66 mmag, F438W−F814W da 15,45 a 12,48 mmag e F606W−F814W da 9,17 a 4,82 mmag. I due dither differiscono di 20,51 mmag in F438W−F814W. Il campione aggiunge una visita indipendente dal 11907. La generalizzazione della correzione resta da verificare e FILTER_COLOR/2 rimane aperto.

