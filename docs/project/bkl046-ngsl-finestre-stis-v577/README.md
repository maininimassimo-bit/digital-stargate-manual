# BKL-046 · Finestre spettrali intorno alla giunzione STIS v577

Il confronto ricalcola i 54 integrali v575 prima di misurare otto finestre diagnostiche nella stessa coorte. Le finestre sono state scelte dopo il confronto originale sulla base della sovrapposizione STIS G430L/G750L, 550–565 nm, e dell'inizio della regione soggetta a fringing di G750L, oltre 750 nm. [Note di riduzione NGSL](https://archive.stsci.edu/prepds/stisngsl/docs/aaareadme.pdf) · [Gratings STIS](https://www.stsci.edu/hst/instrumentation/stis/instrument-design/gratings--prism)

Per HD123657 il rapporto Gaia/HST diminuisce del 12,58% tra 530–550 e 565–585 nm. Il massimo cambiamento assoluto delle altre otto stelle è 1,66%. Tra 730–750 e 750–770 nm il rapporto diminuisce dell'8,50%, contro un massimo assoluto dell'1,02% nel resto della coorte. Dopo la rimozione dell'offset comune v576 restano −9,67% a 800–850 nm e −5,62% a 850–900 nm.

Gli scarti di HD123657 si estendono oltre la zona di sovrapposizione. La prossimità alle due regioni strumentali indica dove confrontare le esposizioni originali dei singoli reticoli. Restano aperti gli effetti della variabilità, della diversa risoluzione e della calibrazione. Questo confronto esplorativo lascia aperta la validazione scientifica.

Per riprodurre la verifica servono i dossier locali v573, v575 e v576, le nove righe Gaia originali, l'archivio STIS NGSL v2 e il runtime GaiaXPy 2.2.0. Il programma accetta percorsi espliciti con `--gaia`, `--ngsl`, `--variability` e `--site`.
