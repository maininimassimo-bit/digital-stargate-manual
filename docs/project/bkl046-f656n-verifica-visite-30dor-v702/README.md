# BKL-046 · Trasferimento degli intervalli F656N a 30 Doradus v702

La prova applica a 30 Doradus i due modelli scalari e i due modelli con termine relativo congelati a NGC 1850 in v700. Usa quattro esposizioni WFC3/UVIS2 FLC da 1345–1360 s, programma HST 11360, acquisite in quattro date diverse. Le coppie non condividono esposizioni e sono tutte esterne al campo di calibrazione. Il protocollo è stato fissato dopo il controllo degli header e del catalogo, prima della lettura dei pixel. [Archivio HST MAST](https://archive.stsci.edu/missions-and-data/hst) · [Calibrazioni v700](../bkl046-ngc1850-f656n-incertezza-relativa-v700/README.md)

La griglia TAN/SIP ha il 94–96% dei punti in comune. Il catalogo Gaia DR3 da MAST fornisce 4399 sorgenti nel cono, di cui 1899 soddisfano i criteri di magnitudine, astrometria e isolamento. Si trovano 408 candidate geometricamente comuni per coppia prima delle maschere DQ e della fotometria. Il calcolo finale usa il WCS completo, le aperture compensate a tre pixel e la mappa di area v699. Si adatta al campo di verifica soltanto lo zero point del rapporto, usando blocchi distinti. Il termine d'incertezza e i moltiplicatori restano quelli di v700. [Servizio MAST Gaia DR3](https://mast.stsci.edu/api/v0/_services.html)

| Coppia, ottobre 2009 | Diagonale nominale | Scalare A | Termine relativo A | Scalare B | Termine relativo B |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20 / 27 | 44/94 | 77/94 | 64/94 | 77/94 | 77/94 |
| 22 / 26 | 56/94 | 83/94 | 69/94 | 83/94 | 80/94 |

Nessuna calibrazione trasferita raggiunge il 95% nominale. Il modello scalare copre l'81,9% e l'88,3%, mentre il modello con termine relativo copre il 68,1–85,1%. Nelle quattro comparazioni a parità di calibrazione il modello con termine relativo è più stretto, con punteggio medio d'intervallo peggiore. I campioni hanno 80 e 78 blocchi di verifica e condividono 51 stelle, quindi le due righe non si aggregano come misure indipendenti. L'esito riguarda questo trasferimento con date di osservazione diverse, in presenza di campo, esposizioni e fondo diversi. Non identifica quale effetto produca la sottocopertura.

## Riproduzione

Passare a geometria.py e verifica.py la radice dell'archivio BKL-046, la directory v702 e il percorso dei pacchetti Python. Per seleziona.py passare soltanto la directory v702 e il percorso dei pacchetti. Gli header, i FITS e la risposta MAST Gaia sono su H:, con impronte nel codice e nel manifesto. I tre riscontri sono riproducibili byte per byte. Nessuna prova nativa PixInsight e nessuna chiusura scientifica BKL-046.
