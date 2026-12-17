# BKL-046 MARS · Collaudo integrato Orion e M20

Il padre rilegge gli XISF di Orion dagli handle sotto custodia durante la stessa transazione in cui deve decidere la continuazione. La pipe resta associata al processo Node originale tramite PID, tempo di creazione e sessione. Il padre attende la conferma della prova Orion, poi emette il consenso monouso M20. Il riscontro terminale deve restituire l'impronta di quel preciso messaggio di avvio.

Due repliche hanno dato lo stesso esito. Il caso atteso ha confrontato 9.461.760 campioni Orion dai file in custodia. L'alterazione di un singolo campione XISF ha fermato la procedura prima del consenso. Un'impronta terminale estranea è stata respinta dopo un consenso valido e prima della classificazione. Gli handle sono stati rilasciati dopo l'uscita del processo testimone originario.

Il collaudo usa FITS codificati reali e artefatti XISF, modello, console e revisione diagnostica simulati. La pipe, i file sotto custodia e il processo testimone sono reali. Il fascicolo non attesta un processo MGC nativo o un'ammissione R4. Restano da collegare il launcher firmato, i callback PixInsight e la revisione del motivo effettivo M20. [Verifica terminale M20](../bkl046-mars-ztf-riscontro-terminale-m20-20261204/README.md)
