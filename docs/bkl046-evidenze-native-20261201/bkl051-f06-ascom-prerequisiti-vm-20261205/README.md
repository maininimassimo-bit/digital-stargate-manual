# BKL-051 F06 · Prerequisiti ASCOM nella VM

L'interrogazione CIM restituisce NetFx3.InstallState = 2, che Microsoft documenta come funzionalità disabilitata. Le registrazioni .NET Framework 3.5 sono assenti e .NET Framework 4.8 risulta installato. Le due viste dei programmi installati non mostrano registrazioni ASCOM o QHY. L'installatore ASCOM 7.1.3 è stato riletto e coincide con la copia verificata.

DSG-Shared usa il ramo Windows build 26300. La soglia documentata per l'installatore autonomo di .NET Framework 3.5 è build 28000. Per questa VM si deve verificare il canale di manutenzione della funzionalità Windows NetFx3 prima di installare ASCOM. L'installazione richiede la possibilità di completare l'eventuale riavvio, da pianificare dopo la fase A826 in corso. La piattaforma ASCOM e il connettore QHY sono componenti distinti. Restano da qualificare la registrazione del connettore, l'enumerazione della 695A-M e il percorso di acquisizione F06.

Nessuna installazione o modifica al sistema. Nessuna richiesta di ammissione.

- [Stati Win32_OptionalFeature](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-optionalfeature)
- [.NET Framework 3.5 su Windows 11](https://learn.microsoft.com/en-us/dotnet/framework/install/dotnet-35-windows-11)
- [ASCOM Platform 7.1.3](https://github.com/ASCOMInitiative/ASCOMPlatform/releases/tag/v7.1.3)
