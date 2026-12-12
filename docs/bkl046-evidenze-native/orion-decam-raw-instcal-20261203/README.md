# BKL-046 · Orion, confronto RAW–InstCal sulle stesse esposizioni DECam

Confronto delle quattro esposizioni r DECam 728257, 728258, 819786 e 819787, acquisite in due notti di programmi diversi. Sono stati richiesti il CCD N5 al centro e N17 in periferia [2,0]. L'indice HDU di ricerca e il parametro di estrazione adottano basi diverse. La prima richiesta ha restituito N4 e N16. Questi file sono conservati come riscontro di trasporto e i loro pixel non entrano nella misura. I sottoinsiemi corretti sono verificati da EXPNUM, nomi HDU, CCDNUM e checksum FITS disponibili.

Il RAW e InstCal sono associati per EXPNUM, OBSID, DATE-OBS, filtro, durata e identità fisica del CCD. La posizione è verificata con regioni ad alta frequenza spaziale su entrambi gli amplificatori e riletta contro LTV di InstCal. Si confrontano i medesimi punti dopo controllo WCS, DQ InstCal, saturazione RAW e taglio Gaia. Il RAW usa sottrazione dell'overscan e guadagno per amplificatore. Si ripete sia con un livello scalare sia con un livello per riga. Flat field e calibrazione fotometrica sono assenti dal controllo RAW.

| Regione | Punti comuni | Sottotessere | Direzione RAW sul cielo | Direzione InstCal | Spearman RAW–InstCal |
| --- | ---: | ---: | ---: | ---: | ---: |
| Centro, N5 | 402 | 16 | 215,7–217,6° | 17,7–19,8° | −0,882–−0,806 |
| Periferia [2,0], N17 | 203 | 8 | 346,2–347,1° | 320,5–323,9° | +0,786–+0,857 |

La tabella usa la variante con overscan per riga. Quella scalare restituisce le stesse correlazioni per tutte le esposizioni. Il cambio al centro persiste nelle porzioni di singolo amplificatore con supporto sufficiente. Il risultato colloca la divergenza tra il RAW corretto per overscan e il prodotto InstCal delle stesse esposizioni. Restano da isolare gli effetti dei singoli stadi fra i due prodotti, in particolare flat field e stima del cielo. Nessuna prova nativa o chiusura scientifica.

[Guida NOIRLab ai prodotti DECam](https://www.ctio.noirlab.edu/noao/sites/default/files/DECam/DECamUG_v2.0.5-ARW.pdf#page=13)

## Riproduzione

`acquisisci.py` conserva le risposte dell'indice e i sottoinsiemi iniziali. `verifica-acquisizione.py` acquisisce i CCD corretti e fissa le impronte. `confronta.py` usa il fascicolo, la directory Python con Astropy 7.2.0 e NumPy 2.3.5 e l'archivio coordinatore BKL‑046 su H:. Il JSON registra soglie, conteggi, posizioni, risultati per amplificatore e verifiche.

