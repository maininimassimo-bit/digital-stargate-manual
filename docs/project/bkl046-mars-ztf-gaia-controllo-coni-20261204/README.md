# BKL-046 MARS · Riferimento Gaia DR3 per Orion e M20

Sono state rilette le 17 coppie ADQL/VOTable archiviate nel preflight SPFC. Il verificatore controlla geometria, SHA-256, stato TAP, colonne attese e limite G ≤ 19,5. I 16 coni M20 condividono 103.558 occorrenze oltre la prima comparsa di ciascuna sorgente. Il conteggio usa gli identificativi distinti e controlla i campi ripetuti. Due esecuzioni hanno dato lo stesso riscontro.

| Regione dei coni | Sorgenti uniche a G ≤ 19,5 | Spettro continuo | Spettro campionato |
| --- | ---: | ---: | ---: |
| Orion | 8.815 | 3.471 | 709 |
| M20 | 190.673 | 54.336 | 8.467 |

A G ≤ 14,91 si contano 664 sorgenti Orion e 7.912 M20 con entrambe le rappresentazioni. Le soglie riportate consentono un confronto con gli intervalli del Small Set. I coni M20 coprono una regione più ampia. Il risultato conta sorgenti nella regione dei coni, prima della selezione sulla sagoma del FITS e sulle maschere SPFC. Il flag di spettro campionato dell'archivio e la disponibilità locale di uno spettro in XPSD sono verifiche distinte. [Gaia DR3, campi dell'archivio](https://gaia.aip.de/metadata/gaiadr3/gaia_source_lite/)

Il rapporto prepara la verifica nativa sullo stesso insieme di coni. Richiede i file restituiti da Gaia get-info, la presenza di spettri con la griglia prevista, conteggi senza troncamento e confronti astrometrici senza abbinamenti ambigui. Il successivo elenco SPFC delle sorgenti effettivamente usate resta un esito distinto. Questa verifica ha usato gli archivi pubblici già conservati e il sorgente installato come riferimento dell'interfaccia. Nessuna richiesta R4, nuovo avvio PixInsight o chiusura scientifica.
