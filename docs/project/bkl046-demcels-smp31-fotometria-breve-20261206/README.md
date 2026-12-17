# BKL-046 — fotometria relativa di SMP31 nelle pose N662 brevi

Il flusso di SMP31 è stato misurato nei CCD nativi di sei pose da 30 s. La WCS individua l'apertura e la maschera DQ seleziona i pixel validi. Il fondo viene stimato fra 5″ e 7″. I fattori di scala rispetto alla prima posa provengono da cinque stelle Gaia. Quattro stelle distinte sono riservate alla verifica dei fattori, con 20 confronti esclusa la posa di riferimento. [FITS e maschere delle esposizioni individuali](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/c680b8a411a245ed4d9d9d14ea5a22c7a615bd0e)

| Raggio | Escursione delle sei pose brevi, rispetto alla mediana | Differenza della posa da 590,71 s rispetto alla mediana |
|---|---:|---:|
| 0,75″ | 65,33% | −13,39% |
| 1,5″ | 16,25% | −5,87% |
| 2,5″ | 1,61% | −0,64% |
| 3,5″ | 4,55% | +1,63% |

La posa da 590,71 s rientra nell'intervallo osservato delle sei pose brevi alle quattro aperture. Nelle stelle riservate delle pose brevi, lo scarto assoluto mediano è 1,78% e il massimo è 31,01%; entrambi restano nel rapporto. L'escursione riportata misura la dispersione nel campione e non è un intervallo di confidenza, un errore assoluto o una qualifica per il mosaico. Il riferimento relativo di 2,5″ mostra l'escursione più bassa fra le aperture esaminate.

I due ricalcoli della sintesi coincidono byte per byte con SHA-256 6bcc92b72f4bc011adf3277bef3db3f5eceaa912686cec7164ab41e3198e8300. FITS, tabelle Gaia e impronte sono archiviati su H:. Il verificatore usa le maschere, il manifesto delle pose individuali e la selezione stellare del confronto N662. [Dati e selezione Gaia](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/5272d9d10fd1944cf9119647f885a5a75f12d7c7)
