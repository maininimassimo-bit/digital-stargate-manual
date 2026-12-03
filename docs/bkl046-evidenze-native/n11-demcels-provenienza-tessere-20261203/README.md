# BKL-046 · Provenienza delle tessere DeMCELS sovrapposte di N11

Le due risposte SIA archiviate identificano 18 prodotti distinti nelle tessere T11, T12 e T16. I 36 ritagli già acquisiti riproducono questi metadati. Tutti riportano lo stesso commit di kred e un campo DATE-OBS uguale al timestamp di generazione DATE. Nessun ritaglio consultato contiene un elenco identificabile delle esposizioni di origine.

Nel commit indicato dai FITS, Swarp.py assegna N_EXP al numero di righe della lista di file consegnata a SWarp. SetupTile.py e SwarpSetup.py generano e consumano le liste per tessera a partire da selezioni di CCD. Per N662 da 30 s, N_EXP vale 32, 20 e 6 per T11, T12 e T16. Questi valori contano gli ingressi SWarp e possono comprendere più CCD provenienti dalla stessa esposizione. La tabella osservativa del rilascio riporta cinque pose da 30 s per il campo LMC_c01. [Codice kred al commit del prodotto](https://github.com/kslong/kred/tree/c3165e39948c77dfaaf4bdd00d273bd1286d3265/py_progs) · [Descrizione del rilascio e tabella delle osservazioni](https://arxiv.org/html/2409.04846v1#S2)

Le differenze tra tessere restano confronti tra prodotti sovrapposti. Per attestare indipendenza servono le liste degli ingressi con una corrispondenza tra file CCD ed esposizione originaria. Il segmento di cielo studiato e il solo conteggio N_EXP non consentono di ricostruirla. [Riscontro di ripetibilità](../n11-demcels-ripetibilita-tessere-20261203/README.md)

Il verificatore legge i FITS e le risposte SIA già congelati. I tre file sorgente kred esatti sono conservati con il rapporto sulle copie locali e possono essere scaricati dal commit identificato con l’opzione `--fetch`. Il riscontro ne conserva le impronte SHA-256. Nessuna prova PixInsight.
