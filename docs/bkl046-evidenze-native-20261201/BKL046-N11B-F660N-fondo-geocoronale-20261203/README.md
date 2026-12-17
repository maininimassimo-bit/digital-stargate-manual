# BKL-046 · Compatibilità del fondo geocoronale con lo scarto F660N di N11B

Sulle 87 aperture FLC con supporto comune, il rapporto tra gli incrementi della visita 02 rispetto alla visita 01, F660N/F658N, vale 1,90–2,96 con mediana 2,45. L'integrazione delle passabande fissate dà un rapporto previsto di 0,027–0,041 per una riga Hα terrestre a 6564,61 Å nel vuoto, nell'intervallo ipotetico ±50 km/s. Per un continuo liscio con indice tra −4 e +4 il rapporto previsto resta circa 0,99–1,01.

Nessuna delle aperture è compatibile con il limite superiore di una somma non negativa di questi due contributi comuni alle bande. Se tutta la differenza F660N fosse attribuita alla sola riga geocoronale prevista, il modello richiederebbe una mediana di circa 35.600 Rayleigh a velocità zero. Applicato nello stesso modo a F658N, tale modello produrrebbe 62–97 volte lo scarto osservato nella banda. [Modello di fondo ACS e definizione del Rayleigh](https://hst-docs.stsci.edu/acsihb/chapter-9-exposure-time-calculations/9-4-detector-and-sky-backgrounds).

Le esposizioni F658N e F660N avvengono a orari diversi. Il limite riguarda un eccesso comune con lo spettro ipotizzato. I metadati dei FITS riportano tempi e angoli solare e lunare. L'origine effettiva, inclusa un'eventuale contaminazione variabile tra le esposizioni, resta da verificare. Nessuna prova nativa eseguita.

Per riprodurre, usare verifica.py con una directory nuova, il runtime Astropy/NumPy e la radice dell'archivio. I riferimenti di passabanda e la mappa FLC sono riletti per impronta.