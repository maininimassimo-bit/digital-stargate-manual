# BKL-046 · Recupero del predecessore del registro v8

L’impronta indicata da v8 è stata trovata nel piano del corpus v600. La rilettura di sei contenitori ZIP verificati ha recuperato gli originali v1–v7. Per ciascuno sono state confrontate dimensione e SHA-256 prima di scrivere la capsula di recupero. Le sette versioni riportano gli stessi 4.920 identificatori e mantengono aperte tutte e sette le famiglie scientifiche.

Il contenuto v7 coincide con l’impronta del genitore dichiarata da v8. Il confronto v7→v8 rileva una sola riga con variazione registrata di stato o residuo, come dichiarato da v8. Il nuovo controllo verifica sei legami per impronta, da v2→v3 fino a v7→v8. Insieme ai 14 già verificati la catena per impronta copre da v2 a v22. Il collegamento v1→v2 resta privo di SHA-256 dichiarata da v2. Entrambi gli originali sono recuperati.

La capsula dei sette originali è conservata su H: e K:. Su GitHub sono pubblicati il riscontro e il verificatore. Il recupero locale non attribuisce diritti di distribuzione né attesta la presenza dei file originali in una release remota.

Per riprodurre, usare Python 3.12. Passare a recupera.py la cartella di uscita, la radice della replica del corpus, la radice dell’archivio coordinatore H:, la radice O: che conserva il verificatore precedente e la modalità generate oppure verify. Il programma legge i contenitori e i metadati già archiviati senza usare GitHub.
