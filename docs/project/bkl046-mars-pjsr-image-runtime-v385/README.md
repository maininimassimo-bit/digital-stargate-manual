# BKL-046 MARS PJSR v385

Il padre candidato sceglie una directory di avvio e un ambiente espliciti. La custodia comprende qt.conf e il provider Qt Windows oltre alle impronte precedenti. Il lettore UIA v384 usa il proprio ambiente esplicito. Dopo l'autenticazione del processo, il padre prende due istantanee dei moduli eseguibili caricati. Verifica PID e ora di creazione, percorsi autorizzati e impronte del binario e dei due moduli Qt attesi.

Nella fixture reale, un processo testimone passa con 27 moduli. Dopo aver caricato da una cartella di prova una copia byte per byte di una DLL Windows, l'inventario osserva 28 moduli e respinge il percorso. Sono respinti anche impronta e ora di creazione difformi. I pin statici della build installata sono verificati. Il profilo UIA nativo è assente e la candidata si ferma.

Questo controllo osserva moduli eseguibili elencati da PSAPI. Serve un riscontro nativo della build senza dati per confermare provider, percorsi e comportamento. Le istantanee non sono un controllo continuo del caricamento. Nessuna ammissione o esecuzione PixInsight.

[Documentazione PSAPI](https://learn.microsoft.com/en-us/windows/win32/api/psapi/nf-psapi-enumprocessmodulesex)