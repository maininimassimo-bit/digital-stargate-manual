# BKL-046 | Traccia degli eventi del loader sui processi testimone

Un processo di prova crea cmd.exe e una replica Python con e senza debugger. Le liste di SID vengono verificate prima di riprendere i figli sospesi. La cattura legge gli eventi notificati dal debugger per i soli processi appena creati. Registra nomi di moduli e codici, senza leggere la memoria dei figli.

Gli esiti con e senza debugger coincidono. Il controllo senza lista restrittiva raggiunge 37. Nei due eseguibili con lista restrittiva si osservano la creazione dell'immagine e i caricamenti di ntdll.dll, kernel32.dll e kernelbase.dll, poi l'uscita 0xC0000142 prima di un breakpoint iniziale. Il controllo mostra moduli successivi, fra cui apphelp.dll. Il controllo Python mostra anche python312.dll. Una notifica di caricamento riguarda la mappatura del modulo. Non permette di stabilire se la sua inizializzazione sia riuscita o quale componente causi il guasto.

Le due tracce grezze sono conservate. Nel controllo Python varia la molteplicità di una notifica msvcrt.dll. Il confronto riproducibile conserva le sequenze ristrette, i codici di uscita, il breakpoint e indicatori predefiniti dei moduli. La prova non qualifica il launcher produttivo, il servizio o PixInsight. Non sono stati modificati il registro R4 o le ACL esistenti. [Eventi di debug Win32](https://learn.microsoft.com/en-us/windows/win32/debug/debugging-events)

Per riprodurre, usare il Python firmatario con -I -S -B passando diagnostica.py e un nuovo percorso JSON assente. Passare quindi la traccia a confronta.py con un altro output assente. Il JSON del confronto coincide in due esecuzioni. Il file replica.json conserva anche la seconda traccia grezza.
