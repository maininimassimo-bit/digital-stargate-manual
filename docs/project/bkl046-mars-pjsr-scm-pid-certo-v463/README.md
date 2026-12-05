# BKL-046 — Identità SCM e privilegio del thread osservatore MARS

Il candidato collega l'identità della sonda al PID di SCM solo dopo SERVICE_RUNNING. Conserva l'handle che ha identificato il processo vivo, verifica l'uscita da quello stesso handle e rilegge configurazione e stato terminale. Negli stati START_PENDING, STOP_PENDING e STOPPED il PID viene ignorato. Un servizio che non viene osservato RUNNING non produce evidenza terminale valida. [Documentazione QueryServiceStatusEx](https://learn.microsoft.com/en-us/windows/win32/api/winsvc/nf-winsvc-queryservicestatusex)

Prima di segnalarsi pronto, l'osservatore verifica SeDebugPrivilege su una copia del token assegnata al solo thread. Ripete l'apertura del contesto soltanto per identificare l'handle e il token della sonda, poi lo chiude prima di attendere l'uscita. Il token del processo chiamante resta invariato. La mancanza del privilegio impedisce l'invio dell'avvio. [Documentazione ImpersonateSelf](https://learn.microsoft.com/en-us/windows/win32/api/securitybaseapi/nf-securitybaseapi-impersonateself) · [Documentazione AdjustTokenPrivileges](https://learn.microsoft.com/en-us/windows/win32/api/securitybaseapi/nf-securitybaseapi-adjusttokenprivileges)

Il collaudo su DSG-Shared ha letto handle e uscita di processi reali con una sequenza SCM simulata. Ha verificato il rifiuto del token ordinario con Win32 1300 prima dell'avvio e la creazione e rimozione effettiva del token di thread usando SeChangeNotifyPrivilege. Ha inoltre respinto un'uscita non zero, un PID RUNNING mancante e la sequenza che non raggiunge RUNNING. La replica è identica.

Queste verifiche coprono le correzioni offline dei primi due rilievi ARB. Restano da integrare l'osservatore, verificare la custodia amministrativa prima dell'esecuzione e collaudare SeDebugPrivilege con il token elevato e la sonda reale in Sessione 0. Nessuna modifica SCM o ammissione PixInsight è avvenuta in questo incremento.

