# BKL-046, creazione sospesa del testimone R18

Il banco riusa il trasferimento di custodia R18 su un registro NTFS isolato. Il processo figlio è un interprete Python testimone. Viene creato con CREATE_SUSPENDED e una lista esplicita che contiene l'handle del lock. Il padre appartiene già al job di prova prima di poter creare il figlio. Il controller verifica l'appartenenza effettiva del figlio e configura il job per terminare i suoi membri alla chiusura dell'ultimo handle.

| Caso | Riscontro |
| --- | --- |
| Nominale | Il testimone attende sospeso. Dopo il nuovo controllo del custode, ResumeThread restituisce 1 e il testimone verifica l'identità NTFS dell'handle ricevuto. |
| Custode termina prima della creazione, dopo il controllo iniziale | Il testimone viene creato sospeso. Il controllo dopo la creazione rileva la perdita del custode e il padre termina il testimone senza riprenderlo. |
| Custode termina dopo la creazione, prima del controllo per la ripresa | Il controllo prima della ripresa rileva la perdita e il testimone sospeso viene terminato senza eseguire il suo codice. |
| Padre termina mentre il figlio è sospeso | Il figlio mantiene il lock. Il controller chiude il job e verifica la terminazione del figlio e la riapertura dello stesso lock. |

I tre record di prenotazione mantengono le stesse impronte. Nessuna ricevuta di rilascio, nessuna ammissione canonica e nessun avvio PixInsight. Il collaudo usa un job posseduto dal controller di replica. Il controllo subito prima di ResumeThread e la chiamata a ResumeThread restano due operazioni distinte. I casi provati riguardano la perdita già osservata del custode. Restano da qualificare la finestra residua, l'integrazione nel launcher reale e il comportamento di PixInsight e dei suoi discendenti.

Riprodurre su DSG-Shared con Python del firmatario, opzioni -I -S -B e collauda.py. Due esecuzioni hanno prodotto lo stesso riscontro. Il banco verifica le impronte dei due collaudi sorgente e della candidata Lease.

[Creazione sospesa](https://learn.microsoft.com/en-us/windows/win32/procthread/process-creation-flags) · [ResumeThread](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-resumethread) · [Limiti del job Windows](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_limit_information)

ARB e RQ hanno riprodotto tutti e quattro i casi su copie indipendenti in DSG-Shared. I verbali fissano le impronte del banco e del rapporto e la RQ lega anche l'impronta del verbale ARB. L'approvazione tecnica riguarda la sola replica.
