# BKL-046 · Topologia del bit DQ 4096 nei prodotti NGC 6888 F656N

Il controllo legge le cinque coppie HST WFC3/UVIS FLT e FLC delle due visite. Verifica gli SHA-256 e le dimensioni dei dieci FITS, la griglia del rivelatore e le impronte delle intestazioni SCI archiviate. Confronta 84.008.960 posizioni sulle dieci coppie di chip. Nelle quattro coppie già misurate riproduce i conteggi del bit condiviso, solo FLT e solo FLC.

| Esposizione | Chip | Pixel FLC con bit 4096 | Componente FLC maggiore, 4 vicini | Componente FLC maggiore, 8 vicini | Componente maggiore dei pixel marcati anche in FLT, 8 vicini |
| --- | ---: | ---: | ---: | ---: | ---: |
| ifiv01leq | 1 | 3.512.584 | 2.208.717 | 2.524.610 | 2.421.412 |
| ifiv01leq | 2 | 2.134.501 | 1.350.614 | 1.688.809 | 1.568.578 |

La componente maggiore comprende il 71,9% e il 79,1% dei pixel FLC marcati nei due chip problematici. Negli altri otto chip la componente FLC maggiore a otto vicini va da 217 a 2.852 pixel. Per ifiv01leq le componenti maggiori dei pixel esclusivi di una versione rimangono sotto 160 pixel. Il rapporto conserva separatamente le componenti, i conteggi per tassello, le adiacenze e i risultati per ciascuna visita.

La coerenza spaziale è presente in entrambe le versioni calibrate. Un flag d’archivio e la sua topologia non stabiliscono la correttezza del singolo pixel né la causa della marcatura. Questi risultati fissano un riferimento per il replay AstroDrizzle e il controllo con le WCS effettive. Il replay e la verifica scientifica rimangono aperti.

Le due esecuzioni hanno prodotto lo stesso SHA-256, `958f4f856a0894dc248d1b3a4539279fa269c0ee2e6e41030eed60a4de7145ea`. Il verificatore usa la stessa struttura di archiviazione degli ingressi del replay, Astropy, NumPy e SciPy.
