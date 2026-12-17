# MUSE A826, riduzione completa prima del cubo limitato alla finestra OH

Il sorgente MUSE 2.8.7 rilegge l'intervallo --lambdamin/--lambdamax prima della correzione atmosferica e della sottrazione del cielo. Restringere lo spettro all'ingresso del comando muse_scipost cambierebbe quindi il dominio della riduzione. Il sorgente salva la tabella individuale PIXTABLE_REDUCED dopo la riduzione e prima del posizionamento e del ricampionamento del cubo finale. Il ramo del cubo finale dipende dalla presenza di cube nell'opzione save.

La candidata per revisione mantiene lo spettro completo e le calibrazioni in muse_scipost e salva la tabella individuale con le evidenze del cielo. In un secondo passaggio si verifica l'impronta della tabella, si applica il selettore esterno di righe FITS in coordinate native e si propone muse_scipost_make_cube con OUTPUT_WCS fisso. Il SOF della prima posa contiene 24 IFU e nessun OFFSET_LIST. Il sorgente salta la correzione degli offset in quella condizione e la ricetta separata posiziona le tabelle native. Le altre pose richiedono il proprio controllo sugli offset. La griglia ESO comune non replica automaticamente la griglia del cubo integrale di una singola posa.

La finestra della combinazione già predisposta usa 6563,11377–6574,36377 Å attorno ai cinque canali centrali. Per il confronto autonomo la proposta aggiunge un margine di 3,125 Å ai bordi degli 11 piani di uscita, poi confronta soltanto l'interno su WCS identica. La sufficienza effettiva del margine e l'equivalenza di DATA, STAT e maschere devono essere misurate sui prodotti rigenerati.

Per cubo e mappa densa, il dimensionamento passa da circa 7,47–7,49 GB a 22,53 MB. Il dato esclude lo stato della ricetta, gli indici ausiliari e la tabella in memoria. In particolare il caricatore della ricetta separata legge l'intera tabella prima di restringerla, e quindi da solo non evita all'incirca 8,71 GiB di tabella secondo il modello storico di ingresso. Le due verifiche producono rapporti identici. Nessun tempo di calcolo o picco residente è stato misurato e il run integrale in corso prosegue.

- [Parametri delle ricette MUSE nel manuale Debian](https://manpages.debian.org/testing/cpl-plugin-muse-doc/muse_scipost_make_cube.7.en.html)
- [Tutorial ESO MUSE](https://ftp.eso.org/pub/dfs/pipelines/muse/muse-reflex-tutorial-17.0.pdf)
