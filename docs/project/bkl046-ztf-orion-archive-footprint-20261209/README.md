# BKL-046 | Copertura delle due coppie mancanti in Orione

Il catalogo esteso aveva tre candidate fra 2″ e 3″. Una era misurabile nelle quattro visite. Le altre due cadevano fuori dai ritagli locali. Abbiamo interrogato i metadati dei quadranti originali per le stesse quattro visite, il campo 408, il CCD 8, il quadrante 1 e il filtro ZTF r. Le due interrogazioni verificano separatamente la copertura del centro e quella di un quadrato di 32″. [Predicati spaziali dell'API ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html)

| Posizione | Centro coperto | Quadrato di 32″ coperto |
| --- | ---: | ---: |
| Controllo al centro del campo | 4/4 | 4/4 |
| Coppia A, 2,391″ | 2/4 | 0/4 |
| Coppia B, 2,749″ | 4/4 | 4/4 |

Per la coppia A, il controllo dei prodotti originali esclude la copertura in tutte le visite richieste. Entro le tre candidate congelate si possono quindi ottenere al massimo due coppie complete recuperando questi stessi quadranti. Per la coppia B la geometria consente la misura. Il recupero ha prodotto cinque FITS complessivi, con errori HTTP 503 per gli altri prodotti e senza un insieme immagine–maschera completo per alcuna visita. L'impronta e la firma iniziale dei FITS sono state verificate localmente. Restano da verificare le intestazioni, le maschere e i fit.

Il campione completo resta di una coppia nella fascia stretta. La prova successiva richiede un campione di conferma con copertura adeguata e gli stessi criteri. I ritagli restituiti e i CSV originali sono negli archivi H: e K:. Il comando `python -I -S -B verifica.py` riproduce il riscontro a partire dai file archiviati.
