# BKL-046 — Coppia VPHAS+ complementare per M20

Il controllo riproduce le 115 celle già qualificate nella coppia VPHAS+ di partenza e valuta le impronte CCD dell’inventario ESO TAP sugli stessi 25 punti per cella delle 154 celle ZTF. Sono state confrontate 27 coppie NB659/r entro 115 minuti di separazione, compresa quella già usata. Tre delle 26 alternative possono raggiungere le soglie geometriche dopo l’unione con le celle attualmente qualificate. [Accesso programmatico ESO e DataLink](https://archive.hq.eso.org/programmatic/)

La prima candidata associa NB659 `ADP.2015-05-11T10:20:31.797` con la posa r `ADP.2015-05-11T10:20:45.120` già verificata. Potrebbe aggiungere 13 celle, quattro nel settore carente. Il limite geometrico dell’unione è 128 celle, ripartite in 37, 25, 26 e 40. Due coppie che sostituiscono entrambi i prodotti raggiungono un limite di 124 celle. La copertura geometrica non garantisce il supporto effettivo dopo la soglia di confidenza.

Il nuovo FITS NB659 è conservato su H: e K:. Il suo DataLink identifica la stessa mappa di confidenza della posa NB659 di partenza. Le intestazioni confermano il filtro e la corrispondenza delle dimensioni di tutti e 32 i CCD. Il controllo successivo deve ancora verificare il campionamento dei pixel della nuova immagine, l’allineamento dei CCD, la confidenza almeno 90 e la regola di almeno 20 campioni comuni su 25 per cella. Nessuna maschera è stata applicata a ZTF.

Per riprodurre lo screening geometrico, eseguire `seleziona.py` passando la radice H:, le directory della prova Orione/M20, del Cigno, dei ritagli M20 a 1800 arcsec, del controllo DQ in coordinate celesti, del modello sul cielo, della prova con maschere note, dei controlli SHASSA e VPHAS+, dell’inventario ESO originale, il runtime scientifico NumPy/Astropy e un nuovo percorso JSON. Impostare `OPENBLAS_NUM_THREADS=1`. I due riscontri sono identici e hanno SHA-256 `52270fa88500fc2696a62e59d48d904eb190d78c09835e79fba87ea53cdee915`.

Based on data obtained from the ESO Science Archive Facility with DOI: [10.18727/archive/65](https://doi.org/10.18727/archive/65).
