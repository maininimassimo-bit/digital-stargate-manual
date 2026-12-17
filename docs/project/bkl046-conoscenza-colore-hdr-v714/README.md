# BKL-046 · Originali su LinearFit, ColorCalibration e HDRMT v714

Il lotto ripristina i rapporti 67–89 della conoscenza storica v1.146. Le impronte sono verificate contro la capsula e l'inventario v590. Sono stati esaminati gli esiti e i limiti, compresi i fallimenti e i risultati negativi. I rapporti conservano le misure e le valutazioni del progetto. [Impronte](impronte.json)

| Ordinali | Evidenza preservata | Limite |
| --- | --- | --- |
| 67–70 | Risposta affine di LinearFit, troncamento alle estremità e sensibilità a morfologia e rumore del riferimento e del target | I rapporti circoscrivono il comportamento ai casi controllati. Restano aperte la robustezza generale e la normalizzazione fotometrica. |
| 71–76 | Fattori per canale, contaminazione delle regioni di riferimento, semantica delle soglie, riferimenti vuoti, rilevazione di struttura e riscalamento RGB | Una maschera verificata numericamente non dimostra l'idoneità astronomica del riferimento. Il riscalamento osservato cambia offset e scala. |
| 77–85 | HDRMT in mono e RGB, bilanciamento dei mezzitoni, conservazione della tinta, supporto comune e maschera di luminosità | Colori e scene sintetici circoscrivono il confronto. Denominatori, casi esclusi dal supporto e ripetizioni dei medesimi ingressi sono espliciti. |
| 86–89 | Differenze tra campo intero, ritaglio e anteprima, effetti dell'estensione del contesto | La sequenza misurata con mezzitoni automatici ha un errore non monotono. Nessun margine universale è dimostrato. |

Per riprodurre le copie eseguire estrai.py con la capsula, l'inventario e una directory vuota. Nessuna prova nativa nuova e nessuna chiusura scientifica. [Lotto v713](../bkl046-conoscenza-fondo-rumore-v713/README.md)