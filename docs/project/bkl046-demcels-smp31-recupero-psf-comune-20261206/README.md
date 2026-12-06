# BKL-046 — recupero del flusso di SMP31 a risoluzione comune

Le covarianze bidimensionali della PSF sono state misurate in ciascuna delle sei pose brevi usando cinque stelle Gaia. I kernel portano le immagini a un modello circolare comune con FWHM 1,753″. Su 24 controlli con stelle riservate, 21 hanno una misura utilizzabile prima e dopo la convoluzione. Nei 21 controlli, gli assi misurati passano dall'intervallo 0,837–1,665″ a 1,697–1,851″. I tre rifiuti rimangono nel rapporto. [Identità e controllo delle stelle Gaia](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/5272d9d10fd1944cf9119647f885a5a75f12d7c7)

Sono state ripetute le stesse 240 combinazioni di pose brevi e maschere DQ delle pose lunghe, applicando le maschere dopo la convoluzione. Il riferimento per l'errore è il flusso della stessa posa breve alla risoluzione usata in ciascun confronto. Le combinazioni condividono pose e maschere. [Prova senza omogeneizzazione](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/be59ef5abde0469fd75e251c61444305e6050047)

| Apertura | Errore assoluto mediano prima | Errore assoluto mediano a PSF comune | Entro ±5% prima / a PSF comune |
|---|---:|---:|---:|
| 1,5″ | 8,14% | 2,33% | 61 / 224 su 240 |
| 2,5″ | 5,94% | 1,71% | 106 / 240 su 240 |
| 3,5″ | 5,72% | 1,62% | 110 / 240 su 240 |

A 2,5″ la convoluzione riduce anche il flusso dell'apertura di riferimento dallo 0,92% all'1,54% rispetto alla misura originale. Il risultato è riferito alla risoluzione comune e alla prova di occultamento su pose brevi misurate. Il recupero nei fotogrammi lunghi reali e la trasferibilità ad altre sorgenti restano da qualificare.

I rapporti di calibrazione, recupero e stelle riservate sono stati replicati byte per byte. Il riepilogo è fissato da SHA-256 d512baabc82937664af470657dd683215642625c40a072f7f7ae5b61d64d1639. I dati sono custoditi su H: e i verificatori rifiutano le impronte difformi.
