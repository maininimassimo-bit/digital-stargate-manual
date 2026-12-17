# BKL-046 MARS DECam · materiali fisici e profilo Gaia

Il candidato apre in sola lettura i tre FITS di Orione su K: fisico e i quattro cataloghi Gaia DR3/SP più MARS su H: fisico. Calcola le impronte dagli handle aperti, rilegge l'identità NTFS e mantiene i file protetti in scrittura fino all'uscita verificata. Un processo separato controlla la lettura e il rifiuto dell'apertura in scrittura per tutti gli otto file.

Il contratto di preflight lega il roster Gaia e il frammento DECam al piano. Il catalogo filtri installato è stato riletto e il verificatore ha controllato una prova simulata di merge. Il profilo effettivo dovrà produrre la rilettura dei percorsi Gaia e le esportazioni del catalogo filtri dallo stesso processo ammesso. Queste impronte saranno generate dopo l'avvio, prima delle fasi scientifiche.

Lo slot 221 è risultato libero. Il file di preferenze ordinarie core-001-pxi.settings ha un'impronta diversa dall'istantanea storica e richiede un nuovo riscontro in revisione. Il collaudo ha usato un testimone, senza ammissione R4 né avvio di PixInsight.
