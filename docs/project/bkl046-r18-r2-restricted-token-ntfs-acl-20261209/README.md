# BKL-046 | Verifica NTFS della custodia RQ con token ristretti

Il banco opera con l'account ordinario su DSG-Shared. Crea un registro temporaneo su C: e un fascicolo di lavoro su O:. Verifica che il token di preparazione sia ordinario. Applica DACL protette con regole esplicite per i due ruoli, più una regola OWNER RIGHTS. Rilegge proprietario, protezione e multinsieme binario delle ACE sui cinque oggetti di prova. Due processi figlio impersonano separatamente una variante ristretta del proprio token e rileggono dal token di thread il SID restrittivo effettivo. Il riscontro contiene i codici Win32 delle operazioni su file reali. [Token ristretti Windows](https://learn.microsoft.com/en-us/windows/win32/secauthz/restricted-tokens)

| Operazione | Custode | RQ |
| --- | --- | --- |
| Leggere il materiale di prova riservato al custode | Consentita | Respinta |
| Leggere il registro | Consentita | Consentita |
| Aggiungere una riga al registro | Consentita | Respinta |
| Sovrascrivere, troncare, rinominare o ottenere accesso DELETE al registro | Respinta | Respinta |
| Ottenere WRITE_DAC o WRITE_OWNER sul registro | Respinta | Respinta |
| Creare un altro file nella cartella del registro | Respinta | Respinta |
| Leggere l'intento locale | Consentita | Consentita |
| Richiedere accesso in scrittura all'intento locale o creare un file di lavoro | Respinta | Consentita |

La riga aggiunta mantiene intatti i byte precedenti. Il materiale riservato è un valore di prova senza chiavi. Le richieste di accesso respinte restituiscono Windows 5. Il banco verifica le DACL operative durante l'impersonazione. L'account proprietario può ancora operare con il token primario e i processi recuperano quel contesto fuori dalla prova. Il risultato non qualifica identità SCM separate, custodia delle chiavi reali, rollback o resistenza all'alterazione concorrente.

Due esecuzioni producono lo stesso riscontro. Per riprodurre usare il Python del firmatario con -I -S -B e collauda.py. Nessun servizio, registro canonico, ammissione R4 o processo PixInsight è coinvolto.
