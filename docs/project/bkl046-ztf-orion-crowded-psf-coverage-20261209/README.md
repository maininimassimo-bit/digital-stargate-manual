# BKL-046 | Copertura delle coppie PS1 nelle visite ZTF di Orione

Il protocollo trasferisce gli stessi criteri di M20 per separazione, contrasto e vicini, e la stessa misura a due componenti. Gli zeri e le variazioni di scala provengono dalle stelle isolate già verificate, disgiunte dai membri delle coppie. Si mantiene la richiesta di entrambe le componenti nelle quattro visite e per tutte e tre le larghezze.

| Supporto | Coppie da catalogo | Coppie complete | Motivi di esclusione |
| --- | ---: | ---: | --- |
| Ritaglio centrale da 600 px, raggio candidati 450″ | 2 | 0 | Fuori dal ritaglio in tutti i 24 fit |
| Intera area verificata dei FITS, raggio candidati 650″ | 4 | 3 | Una coppia mascherata in tutti i 12 fit |

Nei FITS completi si recupera una coppia nella fascia 3–4,5″ e due nella fascia 4,5–6″. Nessuna candidata compare fra 2 e 3″. Il campione resta sotto il minimo di 12 coppie e tre per fascia. Il rapporto conserva i fit e le misure descrittive delle coppie supportate, senza qualificare il trasferimento. Il catalogo in custodia ha raggio 666″; il raggio di 650″ mantiene una fascia di margine per il controllo dei vicini. L'acquisizione di un catalogo con copertura maggiore resta da verificare.

Per riprodurre, impostare OPENBLAS_NUM_THREADS=1 ed eseguire misura.py con Python -I -S -B passando Orion-Poisson-GLS/fonti, M20-Coppie-PS1-Osservate, Orion-PSF-Stelle-Reali, Orione-PSF-Zero-Differenziale e un percorso JSON assente. Per l'ampia copertura, eseguire misura-copertura-ampia.py con gli stessi ingressi e un nuovo output dopo aver prodotto riscontro.json. [Cataloghi Pan-STARRS](https://catalogs.mast.stsci.edu/docs/panstarrs.html)
