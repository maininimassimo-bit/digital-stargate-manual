# Qualifica Windows della scrittura della policy R4

Il pacchetto avvia un servizio temporaneo con account virtuale e SID ristretto su DSG-Shared. Il nome del servizio, la directory e la chiave HKLM di prova derivano da un identificativo univoco. I file del programma e il dispatcher SCM vengono verificati per impronta prima dell'esecuzione.

Il testimone richiede la Sessione 0 e l'identità di servizio attesa. Scrive e rilegge un valore nella chiave di prova. Tenta anche aperture senza mutazione per accertare il rifiuto della creazione di sottochiavi, della modifica della DACL e dell'accesso in scrittura alla chiave sorella. Il processo amministrativo controlla il riscontro, poi rimuove il servizio e le chiavi temporanee.

Questa prova riguarda una chiave HKLM isolata e un servizio temporaneo. Il risultato della prova è nel `riscontro.json` protetto nel dossier univoco in ProgramData. La qualifica della pubblicazione completa su NTFS e dell'identità di produzione richiede riscontri separati.
