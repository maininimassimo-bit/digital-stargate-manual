# BKL-046 · Bootstrap del padre con job, revoca e piano proposto

La composizione consolida le primitive di processo in launch_custody e il parser, il budget e il ricevitore FD4/FD5 in parent_handoff. Il manifest mantiene 30 moduli Python senza estendere il limite sulle sorgenti. Entrambi i descrittori contengono 78 voci, vincolano il nuovo piano proposto e mantengono le impronte del bootstrap e dei moduli effettivamente caricati.

Il banco esegue il launcher persistente, il bootstrap originale e il canale padre candidato fino a PREPARED. Usa un custode isolato con budget, job ed evento di revoca V2. Il wrapper di prova collega la factory del job al custode dopo la rilettura del piano. Le firme del banco sono effimere. La factory del job resta da integrare nel comando di produzione con codice e piano autenticati e da sottoporre a revisione indipendente.

Entrambi i descrittori hanno raggiunto PREPARED e prodotto 78 file ciascuno, con il passaggio V2 confermato e il permesso finale ancora assente.

Il banco non invia start e blocca la creazione di processi nel padre del collaudo. Nessun accesso al registro canonico, nessuna ammissione di produzione e nessun avvio PixInsight.

Riproduzione su DSG-Shared con gli ingressi locali del compositore e con la directory logica temporanea assente:

    node collauda.cjs