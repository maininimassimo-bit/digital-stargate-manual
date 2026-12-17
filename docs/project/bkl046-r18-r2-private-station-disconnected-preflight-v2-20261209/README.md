# Preflight v2 della stazione grafica separata

Su DSG-Shared, il preflight ha trattenuto e verificato i 781 file del runtime Python durante un avvio ordinario. Nei due figli di controllo, lo stesso processo ha restituito PID, sessione, stazione e desktop inattivo osservati e ha caricato `gdi32.dll` e `ole32.dll`. I due figli a token ristretto hanno confermato soltanto l'avvio di Python. `_ctypes` ha restituito errore prima che la stazione o il desktop fossero riletti.

La sessione 2 risultava disconnessa. Il banco ha rifiutato il ramo reale prima di creare eventi o avviare il broker. I due replay hanno prodotto un rapporto identico. [Stati delle sessioni WTS](https://learn.microsoft.com/en-us/windows/win32/api/Wtsapi32/ne-wtsapi32-wts_connectstate_class)

La simulazione ha verificato il rifiuto prima del marker per i due codici consentiti nella sola cella ristretta della stazione senza accesso. Ha inoltre verificato che, se il segnale di chiusura fallisce, il banco conserva l'handle del broker fino al suo stato terminale e poi restituisce l'errore del segnale. La condizione di attesa non ha un limite finale se il broker non termina. Una creazione del processo rifiutata in modo sincrono resta distinta dai due codici di uscita simulati.

Il ramo elevato non è stato eseguito. Le simulazioni non verificano il consenso UAC, la creazione o il ritiro delle stazioni separate, né l'identità dei peer degli eventi. La prova non qualifica SCM, il launcher o l'uso in produzione.
