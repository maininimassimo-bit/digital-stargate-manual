# BKL-046 — Verifica della custodia sigillata v422

Il verificatore distingue il bundle di lavoro dal futuro bundle in sealed-material. Per il bundle sigillato richiede proprietario Administrators e DACL protetta. SYSTEM e Administrators hanno controllo completo. Il servizio ha lettura ed esecuzione. Il gruppo Users non compare nella DACL. Il SID del servizio come proprietario viene respinto anche se l'ACE è di sola lettura.

La verifica effettiva chiede lettura consentita e 17 aperture modificanti negate. Comprende scrittura dati, append, attributi, eliminazione, WRITE_DAC e WRITE_OWNER, e il diritto di eliminare figli sulle directory rilevanti. Un errore di condivisione non vale come accesso negato. Il verificatore congela il file per la lettura, rilascia l'handle per la prova dei diritti, poi confronta identità, byte, ACL e R4. L'impronta del bundle deve corrispondere alla ricevuta terminale e all'osservazione SCM v420. [CreateFileW e condivisione](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew)

Il collaudo ha osservato la condivisione in sola lettura su NTFS e ha respinto una cartella di prova modificabile dal token ordinario. La configurazione protetta positiva e l'osservazione SCM sono simulate. I casi negativi coprono proprietà del servizio, permessi aggiuntivi, WRITE_DAC effettivo, eliminazione tramite antenata, lettura negata, deriva dei byte e uscita SCM fallita. Repliche identiche. Il componente non cambia ACL e non crea una chiave o un bundle sigillato reale.

Resta da costruire la pubblicazione amministrativa del bundle e collegare il verificatore al percorso del servizio con il token reale. Nessuna modifica al registro canonico, ammissione o esecuzione PixInsight.
