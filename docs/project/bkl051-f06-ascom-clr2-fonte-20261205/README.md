# BKL-051 F06, dipendenza ASCOM e CLR 2 dei connettori QHY

La release ASCOM Platform 7.1.3 richiede .NET Framework 3.5 e 4.8 e indica l'abilitazione automatica su Windows 10 e 11. Sul tag effettivo il progetto InstallAware richiama lo script EnableDotNet35.cmd, che abilita NetFx3 tramite la manutenzione Windows senza chiedere il riavvio automatico. Il progetto include anche la registrazione COM x64 di ASCOM.DeviceInterfaces per CLR 2. La copia locale dell'installer corrisponde per dimensione e SHA-256 all'asset ufficiale. [Release ASCOM 7.1.3](https://github.com/ASCOMInitiative/ASCOMPlatform/releases/tag/v7.1.3) ? [Script di setup upstream](https://github.com/ASCOMInitiative/ASCOMPlatform/blob/c5da65c2b857cc921ab9136a15d6b4a84eb75e61/Installer/EnableDotNet35.cmd)

I metadati dei tre connettori QHY precedentemente verificati riportano tutti riferimenti a mscorlib e Windows Forms 2.0.0.0 e a DeviceInterfaces, Utilities ed Exceptions ASCOM 6.0.0.0. I sorgenti upstream v7.1.3 di tutti e tre i componenti includono la build per .NET 3.5. Questo giustifica il controllo NetFx3 anche se .NET 4.8 risulta presente. [Progetto DeviceInterfaces](https://github.com/ASCOMInitiative/ASCOMPlatform/blob/c5da65c2b857cc921ab9136a15d6b4a84eb75e61/ASCOM.DeviceInterface/ASCOM.DeviceInterface.csproj)

La corrispondenza e a livello di progetto e riferimenti statici. Dopo l'installazione occorre rileggere le identita CLR installate e verificare la registrazione e l'attivazione COM nella vista x64 dal contesto interattivo usato da F06. L'analisi non stabilisce che le build installate, l'USB o l'acquisizione siano gia operativi.

Le due esecuzioni del confronto hanno prodotto rapporti con SHA-256 5c3e466d3ad4391f78e35864ee56cabb7c5f4b36bc18af2bdf07ab42883b3811. Lo script rilegge i metadati upstream e il rapporto QHY per impronta.

    python -I -S -B verifica.py RAPPORTO_CLR_QHY INSTALLER_ASCOM nuovo-riscontro.json
