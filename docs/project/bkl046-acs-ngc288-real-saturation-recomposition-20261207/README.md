# BKL-046 — Trasferimento della ricomposizione di nuclei saturi a NGC288

Sono state censite 64 coppie sorgente–posa in otto pose lunghe ACS F606W da 130 s, con due pose da 10 s usate alternativamente come guida e riferimento. Sono state rilette le soglie e le posizioni congelate, le PAM e le impronte degli otto FLT lunghi e dei due FLT brevi. Il programma riusa senza modifica la procedura di ricomposizione NGC104, con il centro e la scia DQ 256 associati alla singola posa lunga.

Le 23 coppie escluse dalla precedente prova di somma della carica restano escluse. Le 41 coppie precedentemente ammesse generano 164 combinazioni di guida e fondo. In 112 il supporto comune rimane sotto i requisiti dopo l’allineamento. Le 52 combinazioni misurabili provengono da 13 coppie sorgente–posa, relative a quattro sorgenti e otto pose lunghe. Le misure riusano entrambe le pose brevi, quindi 52 non è un numero di osservazioni indipendenti.

| Metodo sullo stesso supporto | Mediana dell’errore assoluto di flusso | Entro 5% | Mediana RMS del residuo di gradiente al bordo, e⁻/s |
| --- | ---: | ---: | ---: |
| Somma diretta con scia | 1,16% | 50/52 | 361,48 |
| Raccordo netto o 1 px | 6,96% | 18/52 | 372,09 |
| Coseno 2 px | 4,11% | 32/52 | 325,77 |
| Coseno 3 px | 2,44% | 36/52 | 304,74 |

Su tutte e quattro le combinazioni della stessa coppia sorgente–posa, la somma diretta rimane entro il 5% per 12 coppie su 13. Il raccordo da 3 pixel rimane entro tale soglia per 6 coppie su 13. Per questo terzo raccordo, l’errore assoluto è minore della somma diretta in 18 confronti su 52 e il residuo al bordo è minore in 30 su 52. Il bordo più regolare può convivere con un flusso meno accurato.

In 28 confronti misurabili almeno un fit raggiunge il bordo della griglia di traslazione. I risultati restano condizionati all’allineamento scelto e ai casi che hanno supporto comune. La maggiore accuratezza di flusso rispetto alla somma diretta osservata in NGC104 non si trasferisce al campione NGC288. Due ripetizioni hanno prodotto risultati identici. Nessuna esecuzione PixInsight o chiusura scientifica.

- [Protocollo di ricomposizione NGC104](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/dcf4d32e4ade5282305401707539ab9408404b2d/docs/project/bkl046-acs-ngc104-real-saturation-recomposition-20261207)
- [Evidenza preesistente sulla somma di carica in NGC288](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/4c2a4cd490f940fa37e4f04ede496b401dd80b66)
