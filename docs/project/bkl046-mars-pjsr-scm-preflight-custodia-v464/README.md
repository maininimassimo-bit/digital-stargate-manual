# BKL-046 — Verifica della custodia prima del lancio MARS

Il componente PowerShell controlla il proprietario, la DACL, l'identità NTFS e l'impronta di tutti gli input del programma amministrativo prima di eseguirne il blocco. Legge il descrittore e i dati dallo stesso handle. Tiene aperte le directory senza condivisione dell'eliminazione e i file eseguibili con condivisione della sola lettura. Rilegge le verifiche al ritorno del blocco. Sul file transition.lock conserva un handle di soli metadati, in modo che il processo successivo possa ottenere il blocco esclusivo sui dati. [GetSecurityInfo](https://learn.microsoft.com/en-us/windows/win32/api/aclapi/nf-aclapi-getsecurityinfo) · [GetFileInformationByHandle](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getfileinformationbyhandle)

In Windows PowerShell 5.1, la replica dei 13 file ha consentito il blocco esclusivo di transition.lock durante la custodia. Sono stati respinti il tentativo concorrente di scrittura su un input e la rinomina della directory. Proprietario errato, regola ACL aggiuntiva, hard link e contenuto alterato hanno impedito l'esecuzione del blocco di verifica. La replica è identica.

Il risultato positivo usa il SID ordinario sostituito nella sola replica. La modalità di produzione richiede un token elevato, il percorso fissato e il proprietario Administrators. Restano da collegare il controllo e l'osservatore v463 al medesimo avvio amministrativo e sottoporre il pacchetto aggiornato a revisione. Il servizio non è stato registrato o avviato.

