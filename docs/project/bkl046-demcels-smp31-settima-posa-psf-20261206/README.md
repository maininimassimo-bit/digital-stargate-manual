# BKL-046 · SMP31 · Verifica della PSF sulla settima posa breve

La posa c4d_190109_045932 (810107, 30 s) è stata recuperata
dall'archivio a livello di file e non compare nelle sei pose
brevi del confronto originario. Si riapplica la procedura
congelata di convoluzione reciproca empirica e gaussiana sulla
stessa griglia a 0,26 arcsec, con stima e verifica stellare
disgiunte. Il riferimento lungo è la stessa posa da 590,7106 s
del confronto precedente. Le versioni req e vx derivano dalla
stessa esposizione.

| Versione | Scarto RMS di forma, gaussiano → empirico | Scarto RMS a scala fissa, gaussiano → empirico | Stelle di verifica con forma migliorata |
| --- | ---: | ---: | ---: |
| req | 6,06% → 2,27% | 6,22% → 1,80% | 14/15 |
| vx | 6,07% → 2,28% | 6,17% → 1,83% | 14/15 |

Il risultato conferma su una posa breve aggiuntiva la direzione
del miglioramento di forma osservato sulle prime sei pose.
La differenza assoluta di flusso integrato aumenta leggermente
con il kernel empirico in entrambe le versioni. Le versioni non
aggiungono due osservazioni e il riferimento lungo rimane unico.
La fedeltà a risoluzione nativa dei nuclei saturi resta aperta.

Le due esecuzioni hanno prodotto lo stesso SHA-256 per il JSON:
e07c6dacdde9f86edfd6b0c886b30d9e9e9098860df030f6084489390edc9c1b.
