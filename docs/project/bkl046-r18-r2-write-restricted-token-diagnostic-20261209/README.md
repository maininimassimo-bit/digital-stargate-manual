# BKL-046 | Modalità di restrizione e inizializzazione del processo

La replica usa un runtime Python copiato, vincolato per SHA-256, e ACL protette applicate soltanto a oggetti temporanei. Il test tenta di eseguire un comando inerte e un import Python che terminano con codice 37. La lista dei SID del figlio è verificata prima della ripresa.

| Profilo di replica | cmd.exe | Python | Apertura in lettura del file escluso | Apertura con diritto DELETE |
| --- | --- | --- | --- | --- |
| Privilegi disabilitati senza lista restrittiva | 37 | 37 | non misurata | non misurata |
| Lista restrittiva con controlli ordinari | 0xC0000142 | 0xC0000142 | Win32 5 | Win32 5 |
| WRITE_RESTRICTED con la stessa lista | 0xC0000142 | 0xC0000142 | consentita | consentita |

Il diritto DELETE è misurato aprendo e chiudendo un handle. Nessuna cancellazione è invocata. Le prove di scrittura dati, modifica ACL o proprietario e creazione di nuovi file e directory sono respinte per entrambi i token con lista. Nessun byte del runtime di replica è cambiato. La variante WRITE_RESTRICTED cambia i diritti osservati ma non risolve l'errore del loader; non soddisfa il contratto di isolamento originario e non viene promossa. Il bench non identifica la DLL o la risorsa responsabile e non qualifica SCM o l'identità di servizio. [CreateRestrictedToken](https://learn.microsoft.com/en-us/windows/win32/api/securitybaseapi/nf-securitybaseapi-createrestrictedtoken)

Per riprodurre, usare il Python firmatario con -I -S -B passando diagnostica.py e un nuovo percorso JSON assente. Gli helper e il runtime sono vincolati dai manifest precedenti. Nessuna modifica alle ACL esistenti o al registro R4. Nessuna richiesta di ammissione.
