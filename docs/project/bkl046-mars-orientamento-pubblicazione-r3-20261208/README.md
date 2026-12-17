# Pubblicazione delle ricevute MARS/ZTF R3

Il servizio potra scrivere una ricevuta verificata in una directory protetta, dedicata al proprio ruolo. Il modulo sincronizza il contenuto temporaneo prima di pubblicare il nome finale in esclusiva tramite hard link NTFS. Una rilettura identica permette il recupero dopo interruzioni. Una ricevuta diversa viene respinta senza sostituzione. Un file temporaneo residuo non ha valore di ricevuta.

Il collaudo ha usato processi separati e una replica sul volume NTFS O: della VM DSG-Shared. Gli input sono byte di prova. Il test copre la concorrenza fra otto scrittori identici e fra due scrittori con contenuti differenti. Non esercita la perdita improvvisa di alimentazione.

L'adattatore SCM dovra verificare l'identita e le ACL delle directory installate, derivare il lotto dalla configurazione protetta e mettere a disposizione dei ruoli successivi le sole ricevute pubblicate. Restano da qualificare tale adattatore e la catena operativa in Sessione 0.
