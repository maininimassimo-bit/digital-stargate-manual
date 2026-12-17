# BKL-046 · Rilettura del confronto fotometrico lato supervisore

Il verificatore rilegge 14 ricevute di visita generate dall'ingresso PJSR in Node con testimoni. Controlla la stessa prenotazione e richiesta, l'ordine delle visite e delle stelle, le impronte delle tabelle, la relazione fra flusso e magnitudine e la concordanza delle 1.232 magnitudini con l'oracolo sui timbri di riferimento. La soglia di 10⁻⁸ mag riguarda la parità numerica sullo stesso input. La validazione scientifica richiede ulteriori criteri.

La replica pubblica il file dopo scrittura esclusiva e sincronizzazione, mediante collegamento nello stesso volume, poi rilegge identità e byte. Una collisione lascia il file già pubblicato intatto. Il collaudo ha respinto anche dati mancanti, visite scambiate, richieste diverse, digest alterati, uscite numericamente errate con i digest ricalcolati e perdita della validità. Due pubblicazioni isolate hanno prodotto lo stesso SHA-256.

L'archivio H/K include pacchetti testimone e readback. Per riprodurre usare node verifica.cjs <geometria> <impronte> <magnitudini-di-riferimento> pacchetti.json <directory-vuota> <nuovo-rapporto>. I primi tre ingressi provengono dai pacchetti Lettura-Raster, Custodia-Timbri e Kernel. Il testimone usa gli artefatti dell'ingresso PJSR già pubblicato.

Il file di replica dichiara nativeExecutionVerified=false. Restano il broker reale delle finestre, il riscontro della prenotazione canonica, la ricevuta dell'uscita e la pubblicazione sotto il launcher R4.