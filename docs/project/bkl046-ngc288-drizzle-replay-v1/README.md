# BKL-046 — Parametri e ambiente del replay DrizzlePac su NGC288

I log MAST dell'ultimo passaggio FLC riportano Python 3.12.13, DrizzlePac 3.11.0 e cinque versioni aggiuntive fissate in parametri.json. I parametri dei sette stadi delle due visite coincidono salvo il nome del log. Il preflight verifica le impronte dei trailer e del file MDRIZTAB ACS/WFC, quindi controlla la selezione della riga 3 (ANY, minimo quattro immagini) e i principali valori usati nella rejection.

Il catalogo MAST già acquisito contiene 120 nomi univoci con prefisso delle visite ab/ad. In quel catalogo non sono emerse le maschere crmask né i prodotti intermedi blot, median o le tabelle temporanee pipeline. La ricerca riguarda quel catalogo. Il confronto originale richiede quindi o la disponibilità di altri intermedi storici o l'esecuzione di un replay.

replay.py prepara cinque FLC verificati per visita in directory nuove e permette di eseguire AstroDrizzle soltanto su Linux CPython 3.12.13 con le sei versioni rilevate. Usa i FLC pubblicati con la loro WCS, azzera il bit 4096 prima del calcolo e usa la riga MDRIZTAB fissata. Imposta clean=False per conservare le maschere. Il rapporto prevede pixel flaggati prima e dopo, intersezione delle due maschere, variazioni degli altri bit e riscontro sui 12 picchi per visita. Il replay con i FLC pubblicati può misurare la riproducibilità rispetto all'archivio. Restano da verificare gli stati storici intermedi e le condizioni esatte di allineamento.

Le 98 wheel corrispondono a una risoluzione esplicita manylinux x86-64 per Python 3.12.13. Sono state scaricate con verifica delle impronte e conservate in wheelhouse. Il lock fissa la selezione attuale a partire dalle versioni osservate. I trailer non riportano l'intero ambiente storico. Il preflight sulle copie è riuscito per entrambe le visite. Installazione Linux e replay restano da collaudare.

- [STScI — Running AstroDrizzle](https://hst-docs.stsci.edu/drizzpac/chapter-6-reprocessing-with-the-drizzlepac-package/6-3-running-astrodrizzle)
- [Astral — risoluzione mirata per piattaforma](https://docs.astral.sh/uv/concepts/resolution/)
