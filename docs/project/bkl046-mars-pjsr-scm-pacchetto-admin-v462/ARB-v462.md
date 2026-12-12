# BKL-046 — Revisione ARB del pacchetto amministrativo v462

La sola installazione amministrativa v462 è approvata. Il verdetto si applica all’installatore SHA-256 `955f9021671ef99eba656c224e3551c1d8544475e1c9b9338697bfe85fe2fa4a`, al manifest `36d7f1ef6c4372d7bc312d5dac21609f44ce2e49ed26b5bf492b48f8b4487ab7` e ai 13 membri verificati. L’installazione richiede un processo elevato Windows PowerShell 5.1 senza profilo. La rilettura di byte, proprietario Administrators e DACL protette dopo la rinomina fa parte dell’operazione.

Il primo avvio reale con v461 è respinto fino alla chiusura dei rilievi seguenti.

1. P1. La lettura del token della sonda avviene da un account diverso. Occorre verificare la disponibilità e abilitare temporaneamente SeDebugPrivilege per l’osservatore prima che il tentativo possa essere consumato. [OpenProcessToken](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-openprocesstoken)
2. P1. Collegare il PID al servizio quando SCM restituisce RUNNING. Leggere l’uscita dall’handle del processo acquisito. I PID dei record START_PENDING, STOP_PENDING e STOPPED non costituiscono una prova di identità. [QueryServiceStatusEx](https://learn.microsoft.com/en-us/windows/win32/api/winsvc/nf-winsvc-queryservicestatusex)
3. P1. Verificare proprietario, ACL, inventario e stabilità del percorso amministrativo prima di registrare il servizio e lanciare il codice privilegiato. La guardia interna v461 arriva dopo l’esecuzione del codice che dovrebbe verificare.
4. P2. Per riusare un’eventuale registrazione preesistente servono provenienza verificata e controlli su DACL SCM, trigger e azioni di ripristino.

La revisione è stata effettuata in sola lettura. Il pacchetto e la sonda non sono stati installati o avviati.

