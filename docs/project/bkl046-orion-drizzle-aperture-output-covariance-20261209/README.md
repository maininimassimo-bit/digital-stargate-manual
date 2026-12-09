# BKL-046 | Covarianza e incertezza fotometrica dopo Drizzle in Orione

Il controllo usa due coppie di pose ACS/WFC F658N, con 17 sorgenti nella coppia breve e cinque in quella lunga. Per ogni configurazione sono generate 256 differenze fra pose usando gli ERR dei FLC e rumore gaussiano indipendente sul rivelatore. La stessa estrazione aleatoria alimenta entrambi i pixfrac e le due scale. Le proiezioni usano gli stessi pixel della prova precedente, riprodotta byte per byte. [Correlazione a supporto identico](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/b4d6e7989b34edf46ad95e5129f9efe819c76eab)

Il flusso di differenza comprende l'apertura circolare e la sottrazione di un piano stimato nell'anello 0,55–0,70″. I coefficienti della misura annullano un piano puro entro la tolleranza numerica. La deviazione standard del flusso simulato include la covarianza d'uscita. Il controllo diagonale usa invece le varianze dei singoli pixel nelle medesime simulazioni, con gli stessi coefficienti di apertura e fondo.

| Scala | Mediane del rapporto fra deviazione standard completa e diagonale | Intervallo dei singoli rapporti |
| --- | ---: | ---: |
| 0,025″/pixel | 1,99–2,37 | 1,84–2,48 |
| 0,05″/pixel | 1,17–1,48 | 1,07–1,63 |

Le mediane si riferiscono alle combinazioni di durata, raggio di 0,10″ o 0,25″ e pixfrac. Tutti i 176 rapporti superano 1. Il rapporto sale da pixfrac 0,7 a 1,0 in tutti i 44 confronti appaiati per scala. Le due metà delle simulazioni possono differire fino a 0,54 nel singolo rapporto. I numeri descrivono questo modello e queste aperture. Le configurazioni riusano due coppie di pose e la covarianza d'ingresso non è calibrata. Rimangono aperti il confronto con PixInsight e l'incertezza su altre geometrie e campi.

Riproduzione con `python -I -S -B misura.py TRANSFER_ORIONE BASE_ORIONE METODO_N11B ARCHIVIO RUNTIME_ASTROPY RUNTIME_DRIZZLE RUNTIME_SCIPY OUTPUT.json`. Le repliche hanno prodotto lo stesso JSON.