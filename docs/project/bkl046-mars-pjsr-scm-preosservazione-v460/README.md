# BKL-046 — Osservatore attivo prima dell'avvio della sonda MARS

Il componente prepara l'osservatore v421 prima di invocare il comando di avvio passato dal chiamante. Il via libera interno arriva dopo aver letto la configurazione SCM vincolata e lo stato Stopped. L'osservatore conserva l'identità del processo vista dal vivo, ne attende l'uscita e restituisce il FileTime UTC della verifica terminale, richiesto per collegare la ricevuta v429. Verifica l'ordine tra osservatore pronto, invio dell'avvio, creazione del processo e uscita osservata. [API Windows FileTime](https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/nf-sysinfoapi-getsystemtimepreciseasfiletime)

Su DSG-Shared il collaudo ha usato un processo testimone reale e una sequenza SCM simulata. Ha osservato il processo vivo con handle Win32, ha confermato l'uscita con codice zero e ha verificato l'ordine dei FileTime. Una configurazione alterata e un servizio assente sono stati respinti prima del comando di avvio. Uno stato terminale privo della rilevazione dal vivo è stato respinto. La replica è identica.

Resta da collegare l'osservatore al programma amministrativo v418, che deve conservare l'intento a uso singolo e pubblicare la prova terminale protetta per il servizio effettivo in Sessione 0. Il collaudo non ha avviato il servizio MARS o PixInsight.
