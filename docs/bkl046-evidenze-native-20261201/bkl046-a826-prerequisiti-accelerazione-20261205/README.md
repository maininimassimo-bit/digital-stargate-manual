# A826 · Prerequisiti della VM per l'accelerazione

I contatori del processo QEMU originale sono aumentati fra due letture. Anche i file di lavoro e swap sono stati aggiornati. Queste osservazioni attestano attività del processo. Il seriale non ha ancora emesso la ricevuta terminale e non permette di stimare il lavoro residuo della ricetta.

Il processo in corso usa TCG. Il binario QEMU include WHPX, mentre la funzione HypervisorPlatform risulta disabilitata nella VM DSG-Shared. La verifica nella VM non attesta la configurazione Hyper-V dell'host. Per collaudare un cambio di acceleratore occorrono la verifica lato host dei prerequisiti per la virtualizzazione annidata, una finestra di arresto della VM e un confronto degli output della stessa ricetta con gli stessi ingressi. Il processo originale non è stato interrotto e non è stata modificata la configurazione.

- [Prerequisiti WHPX](https://www.qemu.org/docs/master/system/whpx.html)
- [Virtualizzazione annidata Hyper-V](https://learn.microsoft.com/it-it/windows-server/virtualization/hyper-v/enable-nested-virtualization)
- [Valori InstallState](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-optionalfeature)
