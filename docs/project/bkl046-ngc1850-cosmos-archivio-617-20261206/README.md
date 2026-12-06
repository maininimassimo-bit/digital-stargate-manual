# Ricerca di spettroscopia indipendente per NGC 1850, sorgente 617

L'archivio NOIRLab ha restituito quattro puntamenti TripleSpec e due grezzi COSMOS in modalità fenditura nel riquadro di ricerca. Il puntamento TripleSpec più vicino è a 15,71′. I due grezzi COSMOS sono pose da 1.200 s del 5 gennaio 2021 su N103B, con fenditura 3pxB e dispersore v4k. I due grezzi e le due immagini di acquisizione immediatamente precedenti sono conservati su H: con MD5 di archivio e SHA-256 verificati. [API NOIRLab](https://docs.astropy.org/projects/astroquery/en/stable/noirlab/noirlab.html)

Le pose sono a 135,9″ da 617. Se l'angolo del rotatore registrato è il PA della fenditura e il puntamento intestato cade sulla fenditura, lo scarto trasversale nominale è di circa 14,1″. Le immagini di acquisizione riportano un WCS esplicitamente provvisorio. La fenditura blu è fisicamente decentrata rispetto alla fenditura centrale. Il calcolo è quindi condizionale e non qualifica la copertura di 617. Serve una registrazione astrometrica delle immagini di acquisizione e della posizione della fenditura. [Manuale COSMOS, figura 8](https://www.ctio.noirlab.edu/noao/sites/default/files/instruments/spectrographs/COSMOS/KOSMOS-Manual-v1.8.pdf#page=21)

L'API Gemini ha restituito HTTP 403 richiedendo autenticazione per questa rete. Lo stato di accesso non permette di stabilire se l'archivio contenga osservazioni utili. [API Gemini](https://archive.gemini.edu/help/api.html)

Due esecuzioni del verificatore hanno prodotto lo stesso JSON. I file FITS sono recuperabili tramite l'endpoint NOIRLab /api/retrieve/ seguito dall'MD5 riportato nel riscontro. Eseguire verifica.py indicando la directory con i quattro FITS e i JSON di richiesta e risposta pubblicati, oltre al percorso di un nuovo JSON.
