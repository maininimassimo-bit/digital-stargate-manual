# BKL-046 | Riscontro RQ su un secondo volume

La replica produce l'intento sul volume O: e un riscontro sul volume C: di DSG-Shared. Il contesto del lotto fissa percorso e identità del contenitore su C:. Il rilievo iniziale dei due volumi è verificato sia da Python sia da Node. La registrazione di apertura lega il contenitore, l'impronta del contesto e il lotto.

Prima di firmare, l'emittente crea e sincronizza il fascicolo locale. Registra poi, con creazione esclusiva e sincronizzazione, una copia byte per byte del fascicolo firmato su C: e rilegge entrambi. Nel recupero l'esistenza del riscontro esterno impedisce di trattare come nuova una richiesta priva di intento locale. La mancanza del riscontro atteso o della registrazione di apertura blocca il lotto. Il recupero conserva i file osservati e non produce una nuova firma.

Il banco riproduce i 17 casi precedenti e aggiunge quattro casi di perdita. Il primo rimuove l'intento locale dopo l'arresto reale del firmatario, prima della pubblicazione. Il secondo rimuove intento e ricevuta dopo che la ricevuta era stata verificata. Gli ultimi due rimuovono, separatamente, il riscontro esterno e la sua registrazione di apertura. Due riletture e due richieste successive per ogni caso confermano il blocco e nessuna nuova invocazione RQ.

La replica usa due volumi visibili al sistema guest, un unico account Windows e chiavi effimere. La perdita contemporanea di entrambi i fascicoli con la registrazione iniziale ancora valida, il rollback dell'intero archivio, l'isolamento tra identità SCM, la lettura diagnostica concorrente e la perdita di alimentazione restano da qualificare. Nessun accesso al registro canonico, nessuna ammissione R4 e nessun avvio PixInsight.

Riproduzione su DSG-Shared con collauda.py usando il Python del firmatario e le opzioni -I -S -B. Il banco crea e rimuove cartelle di prova univoche sui due volumi.
