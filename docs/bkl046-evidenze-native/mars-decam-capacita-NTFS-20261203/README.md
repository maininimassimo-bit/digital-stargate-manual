# BKL-046 — recupero capacità per DECam su O:

È stata applicata la compressione NTFS a un solo JSON candidato di lavoro. Prima dell’operazione, sia il file sia il suo membro nello ZIP locale corrispondevano allo SHA-256 registrato. Dopo l’operazione, il file ha conservato percorso, identità NTFS, dimensione logica e SHA-256. I byte archiviati nello ZIP non sono stati modificati. Lo stato canonico R4 è stato riletto e risulta identico.

Lo spazio libero sul volume è passato da 222.658.560 a 1.582.178.304 byte nel riscontro. Il budget parziale degli output DECam è 337.707.008 byte. Il volume ora supera quel budget. Non è stato misurato il picco di lavoro nativo, che comprende anche i file temporanei, i log, la schermata e il margine del filesystem.

Nessun file è stato eliminato o spostato. Nessuna modifica alle partizioni, al VHDX o al checkout. Nessun avvio PixInsight o richiesta di ammissione.
