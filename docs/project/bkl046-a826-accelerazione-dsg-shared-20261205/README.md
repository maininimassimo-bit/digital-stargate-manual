# Accelerazione QEMU per A826 su DSG-Shared

Il binario QEMU espone TCG e WHPX. Una prova con 64 MiB, una CPU virtuale, senza dischi, senza rete e con la CPU ferma ha inizializzato TCG e chiuso via QMP. Due ripetizioni del controllo TCG hanno superato la finestra di attesa QMP. Le elaborazioni A826 TCG già attive sono distinte da questa prova.

WHPX ha fallito l'inizializzazione in tutte e tre le prove. WHvGetCapability ha completato la chiamata e ha restituito HypervisorPresent falso in tutte e tre. La prova non misura una velocità di elaborazione. WSL non risultava installato. Nessuna impostazione di Windows o Hyper-V è stata modificata.

Per rivalutare WHPX sull'AMD Ryzen del PC principale serve verificare la configurazione della virtualizzazione annidata sull'host. La procedura Microsoft per esporre le estensioni richiede che la VM sia spenta. Le sessioni A826 sono rimaste attive e la configurazione attuale resta utilizzabile con TCG. [Virtualizzazione annidata Hyper-V](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/enable-nested-virtualization)