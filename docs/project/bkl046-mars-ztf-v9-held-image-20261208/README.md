# BKL-046 · Controprova della custodia di un file NTFS

Su O: un secondo processo poteva aprire in scrittura un file di prova prima della custodia. Mentre il lettore originario manteneva il file aperto con open_record, lo stesso test ha respinto apertura in scrittura e sostituzione. Identità e SHA-256 sono rimasti uguali. La sostituzione di prova è riuscita dopo la chiusura del lettore.

La prova usa file sacrificabili e il lettore effettivo del pacchetto v7. Descrive il singolo file custodito. Per adottare una custodia più lunga del runtime servono ancora verifica del percorso padre, vincolo degli handle e collaudo con il token SCM.