# NGC 1850, effetto delle tre vicine HST sul profilo H-beta di 617

Il fit usa le posizioni HST gia determinate e la registrazione Gaia di ogni ritaglio. Centro e larghezza del profilo Moffat si stimano soltanto nelle due bande laterali di continuo. I modelli con e senza le tre compagne mantengono lo stesso centro, larghezza, fondo e insieme di pixel. La griglia cambia raggio del fit, beta della PSF, grado del fondo e distanza della compagna piu vicina di +/-0,10 secondi d'arco. Sono misurabili tutte le 32 combinazioni in ciascuno dei tre prodotti.

| Prodotto | Larghezza equivalente con le vicine, 4848–4882 A | Differenza appaiata dovuta alle tre vicine |
| --- | ---: | ---: |
| 15 gennaio 2019 | 5,40–6,02 A | -0,44 a +0,10 A |
| 6 febbraio 2021 | 5,17–5,59 A | -0,14 a +0,03 A |
| Combinato | 5,62–5,80 A | -0,23 a +0,09 A |

La proiezione della stessa finestra H-beta sul filtro HST F487N da un deficit dell'8,57–9,68% nel 2019 e dell'8,22–8,96% nel 2021. L'effetto appaiato delle vicine e tra -0,17 e +0,72 punti percentuali nel 2019 e tra -0,05 e +0,22 nel 2021. [Metodo della proiezione UVIS2](../bkl046-ngc1850-hbeta-muse-hst-proiezione-20261205/README.md)

La depressione attorno a H-beta persiste in tutti i modelli. Il confronto quantifica le tre posizioni HST entro questo modello. Non copre sorgenti non rilevate o emissione diffusa strutturata, e non propaga la covarianza spaziale del cubo. L'ampiezza resta una misura spettrale dipendente dal modello. Il combinato riusa una finestra temporale sovrapposta e non costituisce una terza epoca indipendente.

Le due esecuzioni del fit e della proiezione sono identiche per SHA-256. I nuovi rapporti sono rispettivamente 4a21026fbb7c648aefc342064f5f04aef1dfd7c3e9781766247264fc30a54883 e d163c886f914b55f20b83a76663b9afaaf631dda217c0dc07650951c6437bad6.

    python -B fit.py DIRECTORY_MODELLO DIRECTORY_FITS PROFILI_APERTURA RAPPORTO_VICINI_HST nuovo-riscontro.json
    python -B proietta-separato.py RISCONTRO_FIT DIRECTORY_PROIEZIONE_F487N nuova-proiezione.json
