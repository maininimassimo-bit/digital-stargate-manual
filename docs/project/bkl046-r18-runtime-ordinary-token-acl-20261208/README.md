# BKL-046, accessi NTFS effettivi al runtime R18

Il banco usa il token ordinario di DSG-Shared, integrità media e senza elevazione. Interroga Windows sugli accessi dei 782 file e delle 57 directory del runtime fissato nell'inventario. Le aperture usano OPEN_EXISTING, senza scrivere né impostare flag di cancellazione. Il banco richiede i diritti singolarmente e registra i codici Win32. Una replica scrivibile conferma che la diagnostica riconosce le aperture consentite.

Lettura e attributi sono disponibili per tutti i file e l'elenco è disponibile per tutte le directory esaminate. Windows restituisce codice 5 ai diritti di scrittura, cancellazione e modifica dei permessi o del proprietario. Ogni directory rifiuta inserimento di file, creazione di sottodirectory e cancellazione dei figli. Anche Program Files rifiuta le richieste di modifica considerate. La radice C: consente di creare una sottocartella e rifiuta la cancellazione dei figli.

La directory di collaudo delle attestazioni su O: consente al medesimo token di aggiungere file. Tutti e tre gli script esaminati consentono scrittura, cancellazione e modifica della DACL. Il pacchetto operativo richiede una radice separata con ACL protette e rilettura degli accessi dai token effettivi del servizio e del chiamante. Il controllo riguarda il token che ha eseguito la prova e i percorsi catalogati. Restano da qualificare gli altri token, il bootstrap e le DLL di sistema. Nessuna modifica ai percorsi installati e nessuna ammissione R4.

Riprodurre su DSG-Shared con Python del firmatario, opzioni -I -S -B e collauda.py. L'inventario del runtime e il lettore Windows vengono verificati per SHA-256 prima dei controlli.

[Diritti su file e directory Windows](https://learn.microsoft.com/en-us/windows/win32/fileio/file-access-rights-constants) · [Apertura OPEN_EXISTING](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew)

ARB e RQ hanno riprodotto il risultato su copie indipendenti in DSG-Shared. I verbali fissano le impronte del banco e del rapporto. RQ fissa inoltre quella del verbale ARB.
