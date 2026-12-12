# BKL-046 | Riscontro sulle pose J-PLUS della coppia 418/612

Le due sorgenti appartengono al campo J-PLUS-00782. Le ricerche SIAP puntuali coincidono sulle sei pose in J0378 e J0395 della notte del 7 febbraio 2025. Gli ID TAP associano le pose ai coadd 212796 e 212799, entrambi con campo di riferimento 212789. Per ciascuna banda le tre date delle pose coincidono con quelle elencate dal relativo coadd. I sei FITS completi sono archiviati su H, con SHA-256 nel manifest. CHECKSUM e DATASUM sono validi in tutte e 30 le estensioni FITS.

La misura usa il flusso di ciascuna sorgente sulla stessa posa e calcola la magnitudine differenziale 612 meno 418. Il colore è la differenza tra le magnitudini differenziali J0378 e J0395. Gli anelli del cielo usano coppie di maschera (0,0). Nelle aperture dei nuclei è ammessa condizionatamente anche la coppia (64,320) osservata nei FITS DR4. L'abbinamento delle pose segue l'ordine cronologico per banda.

| Raggio | Tre coppie, mag | Deviazione standard campionaria, mag | Intervallo fra tutti gli abbinamenti, mag |
| --- | --- | ---: | --- |
| 1,50″ | +0,003 / −0,033 / +0,127 | 0,084 | [−0,034, +0,127] |
| 2,25″ | +0,033 / −0,104 / +0,178 | 0,141 | [−0,287, +0,227] |
| 3,00″ | +0,033 / −0,310 / +0,082 | 0,214 | [−0,408, +0,145] |

La misura a raggio 1,50″ è vicina alla differenza di catalogo per apertura corretta di diametro 3″ (+0,010 mag), entro la dispersione fra pose. La fotometria strumentale qui calcolata usa aperture non corrette. Il risultato sintetico con campioni firmati (−0,061 mag) è più vicino al valore di catalogo e alle misure a 1,50″ di quello con campioni negativi azzerati (−0,592 mag). Le singole pose alimentano i coadd del catalogo, e gli abbinamenti incrociati riusano le stesse sei pose.

I metadati TAP di DR4 descrivono il punto zero delle pose come derivato dalla fotometria sintetica Gaia DR3 corretta e associano alle sei pose il metodo 13. Il calcolo differenziale a livello di posa cancella il punto zero costante per ciascuna banda, lasciando possibili contributi da risposta spaziale e correzione di apertura. Non è stato applicato il piano di correzione della calibrazione. Resta necessario un riferimento fotometrico indipendente per questa coppia. Nessun criterio di chiusura scientifica è promosso. [Metadati CEFCA DR4](https://archive.cefca.es/catalogues/jplus-dr4) · [Metodo di ricalibrazione Xiao e colleghi](https://arxiv.org/abs/2309.11225)

Per il replay, eseguire `fotometria.py <directory-runtime-astropy> <directory-FITS-e-manifest>`. Lo script `ricerca.py` accetta la directory di destinazione e la directory del runtime Astropy. L’acquisizione originale conserva le risposte SIAP e l’inventario TAP.
