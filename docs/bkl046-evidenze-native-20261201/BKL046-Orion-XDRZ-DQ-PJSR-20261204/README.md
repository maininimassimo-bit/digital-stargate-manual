# BKL-046 · Collaudo offline del corpo PJSR XDRZ

Il renderer prepara soltanto le sei risorse del testimone monocromatico archiviate e controllate per impronta. Sostituisce i riferimenti XDRZ relativi con i due percorsi assoluti nella cartella di prova e lega il piano, i file e il corpo PJSR. L'uscita è marcata per sola simulazione. Il file generato si ferma se manca il contesto esplicito del simulatore.

Il corpo verifica build, geometria e identità delle finestre prima di restituire campioni e pesi. Esegue prima i due controlli senza maschera, poi quelli con bit riservato e infine quelli con bit di rigetto attivo. Un disaccordo nei controlli preliminari interrompe la sequenza. Il codice non chiude finestre estranee e conserva una ricevuta incompleta in caso di errore, purché il percorso non sia già in uso.

Il verificatore richiede l'impronta del piano fornita dall'esterno, rilegge l'entry point e gli ingressi prima della verifica numerica, respinge ricevute incomplete o riferite ad altri piani e applica il valutatore già fissato. I risultati numerici simulati distinguono entrambe le convenzioni di coordinate a scala 1 e 2. È respinta la maschera ignorata. Due esecuzioni indipendenti riproducono il JSON con 15 casi del corpo PJSR e 8 controlli del verificatore, compresi i rifiuti per immagine o script alterato e impronta esterna errata.

Resta da integrare il corpo in un launcher con custodia di produzione e soggetto revisionato. Il primo controllo reale dovrà confermare origine, geometria e normalizzazione dei pesi di PixInsight build 1719 prima di usare la maschera scientifica. Il collaudo non avvia PixInsight e non richiede ammissione R4.

Per riprodurre, usare collauda.py con il runtime Python verificato, una directory di prova su O, la cartella del dossier precedente, il Node verificato e il percorso di un nuovo file di uscita.

[Maschera monocromatica e valutatore numerico](../BKL046-Orion-XDRZ-DQ-monocromatico-20261204/README.md)
