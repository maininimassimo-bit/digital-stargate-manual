# BKL-046 — Covarianza Gaia XP dal FITS

La verifica v658 usa la stessa sorgente DR3 e lo stesso vettore testimone storico a 343 campioni. Rilegge due copie del FITS prodotto dall'API pubblica GaiaXPy 2.2.0 in v571. Le due copie hanno lo stesso SHA-256 e producono lo stesso riscontro. Il verificatore decodifica il layout fissato e usa la matrice condizionale e il certificato storico ancorati tramite SHA-256.

Nel ramo di fusione a due bande esaminato in GaiaXPy 2.1.5, la covarianza proiettata di ciascuna banda riceve un peso sul solo indice di colonna tramite broadcasting. Una matrice simmetrica C deve invece ricevere i pesi su entrambi gli indici, come C[i,j] × w[i] × w[j], qualora le bande siano combinate linearmente e la covarianza incrociata sia assunta nulla. Il triangolo inferiore storico conserva quindi elementi di una matrice che risulta asimmetrica prima del confezionamento. Ricostruire il triangolo rende la matrice simmetrica per costruzione.

| Controllo sulla sorgente archiviata | Esito |
| --- | ---: |
| Forma quadratica sul vettore storico, triangolo legacy | −0,0941639603 |
| Stesso vettore, correlazione dal FITS 2.2.0 | +0,2238037200 |
| Scarto relativo di Frobenius fra covarianza dal FITS e riferimento condizionale | 3,45 × 10⁻⁸ |
| Scarto assoluto massimo delle correlazioni dal riferimento | 1,56 × 10⁻¹⁵ |
| Scarto relativo massimo del sigma integrato, sei bande tra 400 e 950 nm | 1,77 × 10⁻⁸ |

La differenza residua della covarianza è compatibile con l'arrotondamento dei sigma salvati in float32. La stima usa un'unica sorgente, la propagazione formale condizionale e bande rettangolari. La validazione con un riferimento astrofisico indipendente, le sistematiche, il monobanda e l'uso da PixInsight restano fuori dal perimetro di questa misura.

Per riprodurre usare Python con NumPy 2.3.5 e indicare a verifica.py l'ambiente NumPy, il FITS, la matrice NPZ v571 e il certificato storico dell'ordinale 706. Le impronte sono nel riscontro e il certificato è consegnato nel lotto v657.