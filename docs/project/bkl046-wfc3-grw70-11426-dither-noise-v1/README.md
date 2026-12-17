# BKL-046 · Incertezza della crescita di apertura nei due dither UVIS1 di iaau61

Ho riletto i sei FITS delle due triplette recuperate. Mantengo i centroidi e la maschera DQ congelati, riproduco ciascuna somma a 5 e 10 pixel e propago la varianza ERR con la covarianza dei pixel interni condivisi. I tre modelli usano solo ERR, ERR più errore della mediana del fondo stimato con MAD ed ERR più errore della mediana stimato eliminando un settore di fondo alla volta. L’errore di fondo è comune alle due aperture della stessa posa. [Protocollo](protocollo.json) · [Riscontro](riscontro.json)

| Colore | Differenza fra i dither (mmag) | Incertezza ERR più settori (mmag) | Rapporto assoluto |
| --- | ---: | ---: | ---: |
| F438W−F606W | 19,40 | 5,56 | 3,49 |
| F438W−F814W | 20,51 | 3,84 | 5,34 |
| F606W−F814W | 1,11 | 5,24 | 0,21 |

Entrambi i colori che includono F438W superano tre volte l’incertezza in tutti e tre i modelli. La crescita d’apertura di F438W cambia di 17,04 mmag, quella di F606W di −2,37 e quella di F814W di −3,47. I due colori con F438W condividono le stesse pose e il confronto appartiene a una sola visita. Le stime non includono l’incertezza della centratura, della PSF o della calibrazione del rivelatore. Il risultato individua uno scarto residuo dopo la stima ERR e fondo. FILTER_COLOR/2 resta aperto.

Il replay da archivio usa i sei FLC dal censimento 11426 e il riscontro Gaia incluso nel pacchetto di questo incremento.

