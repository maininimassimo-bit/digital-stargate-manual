# BKL-046 | Sorgenti artificiali nella transizione NGC288

Sulle stesse immagini ACS F606W si iniettano sorgenti gaussiane con posizione nota, FWHM di 2,2 pixel e quattro fasi subpixel. Le posizioni sono decise dalla geometria della scia e dalla maschera comune prima di leggere le intensità. Ogni iniezione avviene separatamente, sul ritaglio di cinque pixel delle immagini già ricomposte e delle pose di riferimento. Si cerca un massimo locale entro un pixel dalla posizione iniettata, usando un'unica soglia per prova.

Il banco riproduce sia la ricomposizione sia il precedente rilevatore dei picchi. Conserva 320 posizioni nella transizione e 316 all'esterno. Quattro posizioni esterne avevano già un picco in almeno una delle immagini e sono riportate separatamente. La tabella usa le posizioni pulite in tutti i metodi. Il contrasto iniettato è espresso in unità della scala robusta dei residui esterni.

| Regione e contrasto | Posizioni | Somma diretta | Raccordo Gaia | Raccordo sulle ali | Posa breve riservata |
| --- | ---: | ---: | ---: | ---: | ---: |
| Transizione, 8 | 320 | 0 | 2 | 4 | 0 |
| Transizione, 16 | 320 | 2 | 4 | 4 | 8 |
| Esterno, 8 | 312 | 214 | 214 | 214 | 234 |
| Esterno, 16 | 312 | 304 | 304 | 304 | 308 |

Al contrasto 16 le due ricomposizioni e la somma diretta recuperano in transizione in una sola coppia sorgente–posa, con assegnazioni di guida e anello ripetute. La posa riservata recupera in tre coppie sorgente–posa. Il confronto misura la difficoltà del rilevatore su fondi e morfologie diversi. Le iniezioni dopo la ricomposizione non attraversano la saturazione, il raccordo o la ristima astrometrica. Il tasso di rilevamento astronomico e la prova nativa restano aperti.

Due esecuzioni hanno prodotto lo stesso JSON. Riprodurre con `OPENBLAS_NUM_THREADS=1` e Python `-I -S -B misura.py`, passando le cartelle della ricomposizione WCS qualificata NGC288, del rilevatore NGC288, del runtime NumPy/Astropy e di SciPy 1.16.3, quindi un nuovo output. [Rilevatore congelato](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/88a2b4534e1a1f316fbe84919ffcfd5cea2a7dd3)
