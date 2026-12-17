# BKL-046 · Ricerca di campi WFC3 meno affollati

Dopo il veto per affollamento nei dati di 47 Tucanae e Omega Centauri, questa ricognizione cerca un nuovo campo per lo stesso confronto delle correzioni d'apertura. Sono stati esaminati i programmi GO-14118 e GO-14662 per i campi periferici di Omega Centauri, GO-13723 per Kiso 5639 e GO-16667 per i puntamenti MACS. La ricerca ha conservato F438W, F606W e F814W e la finestra temporale di 0,05 giorni del protocollo di misura.

Sono stati risolti i prodotti pubblici FLC delle singole esposizioni a partire sia dagli identificatori MAST delle associazioni sia da quelli delle esposizioni direttamente indicizzate. Per 226 prodotti univoci sono stati acquisiti con HTTP Range i primi 57.600 byte. L'intestazione primaria attesta strumento, rivelatore, identità, epoca, filtro e stato della calibrazione. La prima estensione SCI fornisce RA_APER e DEC_APER, usati per la preselezione geometrica. La distanza massima tra le tre coppie deve essere al massimo 30 secondi d'arco. Il limite geometrico è una preselezione e la verifica del supporto comune a livello dei pixel resta necessaria per qualsiasi terna futura.

| Candidati | Terne entro 30 secondi d'arco | Minimo intervallo compatibile col puntamento |
|---|---:|---:|
| Kiso 5639, GO-13723 | 8 | 0,07462 giorni |
| Omega Centauri, GO-14118 | 330 | 0,30667 giorni |
| Omega Centauri, GO-14662 | 330 | 0,18078 giorni |
| Campi MACS, GO-16667 | 0 | — |

Nessuna delle 668 terne geometriche rientra nella finestra temporale. I campi sono stati raggruppati per programma e valore TARGNAME. La copertura è limitata ai prodotti restituiti dalle query salvate per questi quattro programmi. La replica della selezione ha restituito byte identici. I pixel dei FITS non sono stati elaborati e questo riscontro non chiude criteri scientifici BKL-046.

Fonti [MAST API](https://mast.stsci.edu/api/v0/_services.html) · [Studio sui campi periferici di Omega Centauri](https://arxiv.org/abs/2107.08726) · [Osservazioni WFC3 di Kiso 5639](https://assets.science.nasa.gov/content/dam/science/missions/hubble/releases/2016/06/STScI-01EVSR3V3N68Y60BQHZXTQMFX0.pdf).

