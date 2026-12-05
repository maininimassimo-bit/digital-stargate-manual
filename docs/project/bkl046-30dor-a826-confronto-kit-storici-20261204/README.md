# BKL-046 · 30 Dor A826 · Confronto delle distribuzioni storiche MUSE

Il log della produzione A826 registra 11 invocazioni di quattro ricette MUSE 1.6.1. Nei kit pubblici adiacenti 1.6 e 1.6.2 il sorgente delle quattro ricette è identico byte per byte. Coincidono anche gli archivi di CPL 7.0, CFITSIO 3.36, WCSLIB 4.24, FFTW 3.3.4 ed EsoRex 3.12.3. [Grafo della riduzione A826](../bkl046-30dor-a826-grafo-riduzione-20261204/README.md) · [Distribuzioni ESO](https://ftp.eso.org/pub/dfs/pipelines/muse/)

L'inventario completo rileva 7 file C o header differenti. Le differenze interessano anche il codice IDP condiviso e il post-processing. Le note incluse nel kit attribuiscono alla 1.6.1 la correzione di ABMAGLIM per i mosaici e l'adeguamento allo standard SDP. Poiché il log A826 usa proprio sdpCube, la 1.6.2 è una candidata per la ricostruzione comparativa. L'identità dell'eseguibile storico e la parità degli array richiedono ancora evidenza diretta. La riduzione 1.6.1 esiste nei prodotti distribuiti da ESO, mentre nell'indice pubblico consultato sono elencati 1.6 e 1.6.2. [Descrizione ESO dei prodotti MUSE](https://www.eso.org/rm/api/v1/public/releaseDescriptions/102) · [Archivio AIP](https://data.aip.de/projects/musepipeline.html)

La combinazione originale ha ricevuto quattro tabelle di pixel per 37424,86 MB registrati nel log e ha generato un cubo di 319 × 321 × 3801 voxel. La cifra è un volume di input, da distinguere dal picco RAM. La riproduzione comparativa dovrà misurare il picco di memoria nell'ambiente Linux scelto e confrontare WCS, flusso, varianza e maschere con il prodotto archivistico, separando i valori scientifici dalle intestazioni IDP.

Due esecuzioni hanno prodotto l'impronta SHA-256 c6f03a9585b188faa4d67f56d29d24ccb0188e2460d0648085a3baade01cb11c. Il confronto è statico. Ricette eseguite e chiusure scientifiche in questo incremento: zero.

[Verifica](verifica.py) · [Riscontro](riscontro.json)
