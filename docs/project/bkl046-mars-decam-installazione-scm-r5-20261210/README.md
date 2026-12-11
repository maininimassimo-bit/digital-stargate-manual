# BKL-046 MARS DECam — installazione inattiva SCM R5

Il candidato verifica l'attestazione GitHub, le impronte del pacchetto e lo stato fermo del servizio di commissionamento. Crea una directory NTFS con regole esplicite prima di depositare i file. Il SID del servizio ottiene lettura ed esecuzione. La directory finale compare solo dopo la rilettura di tutti i file e dei permessi. Un'installazione esistente viene rifiutata. Il passo non esegue il servizio e non cambia ImagePath, configurazione SCM, prenotazioni o chiavi.

La prova su DSG-Shared ha copiato e riletto 50 file in una replica NTFS, inclusi i 41 componenti del runtime. Con un token ristretto di prova, Windows ha ammesso lettura ed esecuzione e ha respinto creazione, cancellazione e modifica dei permessi. Un errore di verifica ha lasciato assente la directory finale. La rilettura del servizio effettivo ha confermato che la configurazione di commissionamento è rimasta ferma e invariata.

In produzione la cartella usa il SID del servizio effettivo e proprietario Administrators. Quella configurazione deve ancora essere applicata e riletta con l'attestazione valida. Nessuna installazione di produzione, richiesta R4 o esecuzione PixInsight.
