# BKL-046 · Trasferimento delle correzioni WFC3 nel Quintetto di Stephan

Il censimento MAST ha individuato tre puntamenti del programma GO-11502 con esposizioni positive nelle bande F438W, F606W e F814W. Gli identificatori delle nove esposizioni sono stati congelati prima di leggere i FITS. Tutte le terne osservate hanno uno scarto tra gli inizi di circa 22,6 minuti, entro il limite di 72. I puntamenti appartengono alla stessa regione celeste e possono condividere sorgenti.

| Puntamento | Visita | Picchi F606W UVIS1 / UVIS2 | Sorgenti ammissibili |
|---|---|---:|---:|
| NGC-7318B-UVIS1 | iacr51 | 9.676 / 14.079 | 0 |
| NGC-7318B-UVIS3 | iacr03 | 14.662 / 15.173 | 0 |
| NGC-7318B-UVIS4 | iacr04 | 13.022 / 14.973 | 0 |

La regola di isolamento segnala un vicino per 55.445 degli 81.585 picchi F606W. Questo conteggio indica la risposta dell'algoritmo. La regola valuta anche massimi finiti con flag DQ nella zona di ricerca del vicino, quindi il conteggio da solo non dimostra che siano tutti oggetti celesti. Centroidi, fondo e aperture hanno mantenuto i controlli DQ del protocollo. Con zero sorgenti simultaneamente ammissibili, le statistiche di trasferimento restano vuote per tutte le correzioni. Il controllo supplementare Gaia DR3 aveva 479 sorgenti nel cono e nessun candidato fotometrico in ingresso. La corrispondenza delle coordinate su casi positivi rimane da verificare.

La misura e il rapporto Gaia sono stati ripetuti con risultati identici byte per byte. Le tabelle di energia racchiusa sono quelle già congelate per il confronto con le precedenti prove. La validazione delle tabelle STScI revisionate nel 2026 resta separata. Il risultato è sperimentale e lascia aperto il criterio scientifico.

Fonti [MAST API](https://mast.stsci.edu/api/v0/_services.html) · [Dati Hubble del Quintetto di Stephan, NASA](https://science.nasa.gov/asset/hubble/galactic-wreckage-in-stephans-quintet/) · [Condizioni DQ WFC3](https://hst-docs.stsci.edu/wfc3dhb/chapter-2-wfc3-data-structure/2-2-wfc3-file-structure) · [Aggiornamento STScI 2026](https://www.stsci.edu/contents/news/wfc3-stans/wfc3-stan-issue-53-july-2026).

