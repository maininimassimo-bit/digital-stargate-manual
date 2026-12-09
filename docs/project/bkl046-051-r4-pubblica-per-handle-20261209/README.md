# R4 · Pubblicazione tramite handle NTFS

Il candidato mantiene aperti gli antenati della singola destinazione durante la scrittura. Crea un file temporaneo con apertura esclusiva, sincronizza e verifica i byte attraverso lo stesso handle. Prima della rinomina verifica nuovamente mandato e predecessore. Pubblica tramite `SetFileInformationByHandle` e rilegge l'impronta e l'identità NTFS della destinazione. Nella VM, il tentativo con destinazione relativa a `RootDirectory` ha restituito Win32 87. La variante collaudata usa il percorso assoluto mentre gli antenati sono trattenuti senza condivisione per l'eliminazione.

La replica ha verificato 22 pubblicazioni, comprese le quattro sostituzioni previste. Ha respinto la rinomina del file temporaneo o della sottocartella mentre la pubblicazione li teneva aperti, un predecessore con hard link, byte alterati e un percorso nello `state`. Ha conservato sia un file temporaneo parziale abbandonato, sia una destinazione comparsa dopo la verifica iniziale.

Questo collaudo qualifica la pubblicazione dei file su NTFS e usa un'autorizzazione di prova. Restano da collegare il mandato effettivo, il registro `HKLM` e i controlli di esclusione di altri scrittori per la finestra tra la rilettura di un predecessore esistente e la sua sostituzione. Il coordinatore canonico e il gate non sono stati modificati.
