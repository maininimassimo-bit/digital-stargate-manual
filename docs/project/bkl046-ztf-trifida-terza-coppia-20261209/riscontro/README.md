# BKL-046 — Terza coppia ZTF al centro della Trifida

Le notti del 10 maggio e 7 giugno 2025 sono la prima coppia completa del piano già congelato. L'acquisizione iniziale si è interrotta su una verifica dei metadati in un tentativo parallelo. La seconda acquisizione ha conservato tre risposte con ricevuta. La quarta era già stata salvata dalla prima e manca dell'URL specifico del ritaglio nella ricevuta. Tutti e quattro i FITS sono stati riletti con gli stessi controlli di identità e copertura. Il ricalcolo verifica anche la registrazione delle due maschere. Due esecuzioni danno un riscontro identico. [Piano di recupero](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/1adbcc5eb4288189841053c70090dcd4bd753034) · [IRSA ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html#cutouts)

| Stelle di verifica | P90 forma, senza filtro → momenti (arcsec²) | P90 flusso a 3 px | P90 flusso a 7 px |
| --- | ---: | ---: | ---: |
| 6 | 0,767 → 0,178 | 1,224% → 1,552% | 1,510% → 1,917% |
| 11 | 0,772 → 0,093 | 3,467% → 4,030% | 1,973% → 1,731% |

La riduzione del residuo di forma si ripete sulle due nuove notti. L'errore relativo di flusso aumenta a 3 pixel in entrambe le metà e a 7 pixel dipende dalla metà. Le due nuove notti riusano il CCD 11 e la selezione Gaia originaria. Restano aperti la generalizzazione del flusso assoluto e il confronto con PixInsight. L'archivio dei quattro FITS è verificato su H: e K:.