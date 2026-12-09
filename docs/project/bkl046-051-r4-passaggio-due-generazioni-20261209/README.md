# Passaggio R4 tra due generazioni

Su DSG-Shared un processo separato usa due file di blocco NTFS con identità distinte. La generazione nuova parte con il blocco in sola lettura. Il processo rende non scrivibile il blocco della generazione precedente, pubblica il selettore con le due identità e infine rende scrivibile il nuovo blocco. In ogni scenario il processo esce bruscamente con codice 73 prima di rilasciare gli handle.

| Fase dell'interruzione | Acquisizione R4 precedente | Apertura esclusiva del nuovo blocco |
| --- | --- | --- |
| Prima di proteggere il blocco precedente | Riuscita e rilasciata in replica | Selettore respinto |
| Dopo la protezione del blocco precedente | Win32 5 | Selettore respinto |
| Dopo la pubblicazione del selettore | Win32 5 | Win32 5 |
| Dopo l'apertura della nuova generazione | Win32 5 | Riuscita |

Il selettore alterato, con l'identità nuova sostituita da quella precedente, è stato respinto. La prova della generazione precedente usa il codice storico di acquisizione. La prova della nuova verifica il selettore e apre il file con Win32 senza avviare il client R4.

Il risultato copre l'arresto del processo su NTFS locale. L'avvio produttivo richiede ancora la custodia reale di entrambi i blocchi e del selettore, il collegamento al client R4 e la verifica del recupero con tali vincoli attivi. Il registro canonico è rimasto fuori dal collaudo e PixInsight è rimasto chiuso.
