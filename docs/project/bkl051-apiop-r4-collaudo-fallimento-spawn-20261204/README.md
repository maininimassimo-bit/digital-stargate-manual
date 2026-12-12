# BKL-051 — Regressione sul rilievo ARB-APIOP-R4-001

Il rilievo originale riguardava la perdita dell'osservazione asincrona di errore e chiusura quando la validazione anticipata del processo figlio falliva. Il collaudo usa il modulo correttivo probe_common_owner_r3.cjs installato su DSG-Shared, verificato per SHA-256, e si riferisce al verbale ARB originale riletto.

In ciascuna replica, per i ruoli guardian e parent si prova una creazione con eseguibile locale deliberatamente assente. Node restituisce l'oggetto originale e segnala ENOENT in seguito. Il modulo conserva l'errore primario di validazione, l'errore asincrono e la chiusura non zero dello stesso oggetto. Lo stato impedisce di proseguire. Lo stesso controllo passa nei sei casi modellati in cui la lettura del PID, dello stream o del suo handle genera un'eccezione.

Due repliche identiche su K:. SHA-256 `7a4db9d351f555beb8df08cae88dd014225006b6878cb43e679e2c76ea02f956`. Il controllo non richiede un processo figlio avviato con successo. Nessuna invocazione del coordinatore, modifica al registro o esecuzione PixInsight. Il risultato copre il rilievo di gestione dell'errore, senza sostituire approvazione operativa o validazione scientifica.
