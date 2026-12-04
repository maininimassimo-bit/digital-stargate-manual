# BKL-046 MARS v12 · Persistenza del tentativo di chiusura in replica

Il collaudo combina il collegamento firmato con la creazione esclusiva del tentativo, il flush con rilettura e un secondo controllo immediatamente prima della chiamata che rappresenta la chiusura. Riapertura, ripetizione del mandato e concorrenza sono provate in processi Node distinti su una directory NTFS di laboratorio. Le chiavi effimere restano in memoria e sono condivise dai processi di prova tramite pipe.

- Dopo un arresto prima della creazione del tentativo, la prova può eseguire il primo tentativo. Dopo la sua pubblicazione, un nuovo processo si ferma prima di una seconda chiamata.
- Dopo un arresto fra la chiamata e la ricevuta, la custodia rifiuta l'insieme incompleto. Dopo la pubblicazione della ricevuta, l'esatto tentativo e l'esatta uscita superano il verificatore RECONCILE di laboratorio.
- Un mandato scaduto dopo la pubblicazione, il rifiuto della seconda guardia e un'uscita non zero lasciano il tentativo senza ricevuta di uscita qualificata. Nella corsa fra due processi, la chiamata di chiusura avviene una sola volta.

L'esecutore qui presentato accetta soltanto directory isolate di laboratorio. La chiamata di chiusura è simulata; il lettore NTFS delle ricevute è quello archiviato, verificato per SHA-256. I due collaudi e le due riletture di custodia coincidono byte per byte. L'archivio H conserva 38 file di evidenza con impronte interamente rilette e SHA-256 01956ad3f2cdfde621c37db0782ccfc53db23232f80161372adcf5476f5eae08.

Il test copre arresti del processo e concorrenza. Restano da qualificare la custodia elevata di produzione, la chiusura dell'istanza originale sotto il mandato effettivo e la riconciliazione canonica. Il registro R4 e la finestra PixInsight sono rimasti intatti.

[Riscontro](riscontro.json) · [Rilettura con la custodia NTFS](riscontro-custodia.json) · [Collaudo](collauda.cjs)