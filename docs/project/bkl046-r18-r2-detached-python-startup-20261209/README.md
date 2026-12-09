# BKL-046 | Modalità di avvio Windows e runtime Python ristretto

La replica separa la creazione del processo, l'inizializzazione dell'interprete e l'importazione di un'estensione nativa. Mantiene la stessa lista di SID restrittivi e usa ACL limitate agli oggetti temporanei del banco.

| Prova con la lista restrittiva | Esito |
| --- | --- |
| Testimone minimo console, CREATE_NO_WINDOW | 0xC0000142 |
| Stessi byte del testimone console, DETACHED_PROCESS | Uscita attesa 37 |
| Testimone PE grafico senza interfaccia | Uscita attesa 37 |
| cmd.exe, DETACHED_PROCESS | Uscita attesa 37 |
| Python isolato, DETACHED_PROCESS senza collegare i flussi standard, prova con json e ctypes | Uscita 1 |
| Python isolato, DETACHED_PROCESS con lista esplicita di tre handle, interprete e json | Uscita attesa 37 e marker |
| Stesso Python con import ctypes | Uscita 1, ImportError durante il caricamento di _ctypes |

Con il testimone minimo, gli esiti coincidono con e senza debugger. Le due modalità console usano gli stessi byte. La variante grafica modifica soltanto il campo PE Subsystem. Nei controlli del runtime, i 781 file e i dodici controlli effettivi sul perimetro di replica coincidono con i riferimenti. La prova dei flussi passa esclusivamente tre handle di file di prova, con input vuoto e due file di output dedicati. Il controllo senza lista restrittiva raggiunge 37 anche dopo l'import ctypes.

Il risultato distingue il guasto d'avvio originario dal successivo errore di inizializzazione dell'estensione. Rimangono da qualificare la causa di quest'ultimo, le pipe effettive del launcher, il protocollo IPC, l'identità di servizio e i controlli R4. Nessuna prova produttiva o PixInsight. [Flag di creazione dei processi Win32](https://learn.microsoft.com/en-us/windows/win32/procthread/process-creation-flags) · [Formato PE](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format)

Per riprodurre, usare il Python firmatario con -I -S -B. Eseguire diagnostica.py, runtime.py e stdio.py con percorsi JSON assenti. runtime.py verifica l'impronta del riscontro minimo già archiviato. stdio.py verifica l'impronta del riscontro runtime già archiviato. Le tre coppie di esecuzioni locali producono byte identici.
