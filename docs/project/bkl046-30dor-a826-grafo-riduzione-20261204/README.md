# BKL-046 · Ingressi e prodotti intermedi della riduzione A826

Il log ESO è stato convertito in un grafo ordinato delle 11 invocazioni registrate. Ogni ingresso SOF conserva nome storico, ruolo e ordine. Le 238 voci comprendono 96 riferimenti a prodotti identificati nell'archivio, due riferimenti allo stesso candidato LSF storico e 140 riferimenti a prodotti intermedi. Per ogni intermedio il grafo indica la ricetta precedente e il nome di uscita registrato da EsoRex.

Le cinque invocazioni muse_scibasic alimentano muse_create_sky e i quattro muse_scipost. Questi producono le quattro tabelle ridotte usate da muse_exp_combine. I riferimenti alle uscite sono stati verificati contro le righe di creazione prodotto del log. L'archivio locale conserva sei grezzi, i master bias e flat integrali e i file statici o di calibrazione associati. Il candidato LSF della posa cielo è registrato separatamente, perché il suo collegamento al file di produzione del 2016 resta incerto.

Il sorgente EsoRex 3.12.3, corrispondente alla versione del log, è stato conservato su H con checksum ESO verificato e SHA-256 registrato. Ho esaminato anche quattro RPM storici Fedora 23 della serie 1.6. La libreria contenuta si identifica come muse/1.6, mentre il log riporta la release 1.6.1. I sorgenti pubblici adiacenti 1.6 e 1.6.2 restano opzioni per una ricostruzione comparativa. [Archivio sorgente EsoRex](https://ftp.eso.org/pub/dfs/pipelines/libraries/esorex/) · [Indice delle distribuzioni MUSE](https://ftp.eso.org/pub/dfs/pipelines/muse/) · [RPM MUSE Fedora 23](https://ftp.eso.org/pub/dfs/pipelines/repositories/stable/fedora/23/x86_64/esopipe-muse-recipes/)

Il grafo è un ingresso per una riproduzione controllata. Per attribuire la depressione alla fase di combinazione servono ancora un ambiente compatibile, la generazione delle tabelle di pixel e il confronto da capo tra ricostruzione completa e ricostruzioni senza ciascuna posa. Nessuna ricetta o prova PixInsight è stata eseguita.

[Confronto fra cubi già ricampionati](../bkl046-30dor-a826-miscela-pose-20261204/README.md)

Due letture integrali, pari a 11974700160 byte ciascuna, hanno prodotto lo stesso grafo con SHA-256 cf2b388d8428d836b0f6378b60e7aec0ef4aaed11fdbcedb2968d6434b586b8b. Le due ispezioni statiche degli RPM coincidono con SHA-256 7f384e78204c0fb3735cfe65851144c4366e3817131e4f43d79aecc15904d4a0. I file sorgente e i pacchetti sono conservati su H.
