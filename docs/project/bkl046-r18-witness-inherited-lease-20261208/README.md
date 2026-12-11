# BKL-046, custodia R18 durante la creazione di un processo testimone

Il banco riusa il codice di trasferimento R18, la candidata Lease prevista dal collaudo originario e un registro NTFS isolato. Il custode termina dopo il controllo iniziale e prima che il padre invochi CreateProcess attraverso Python. Il padre originale avvia un solo testimone, conserva il processo restituito dopo il controllo fallito e respinge un secondo tentativo.

Sono eseguiti due casi. Nel primo il padre rende temporaneamente ereditabile l'handle del file già aperto in esclusiva e lo passa tramite una lista esplicita, con close_fds attivo. Il figlio verifica l'identità NTFS dell'handle ricevuto senza riaprire il file. Un processo separato riceve Windows 32 tentando di aprire il lock quando il testimone è ormai l'unico titolare. L'apertura riesce solo dopo l'uscita del testimone. Nel controllo negativo l'handle è omesso dalla lista. Il lock è riapribile dopo l'uscita del padre mentre il figlio è ancora vivo.

I tre record di prenotazione mantengono le stesse impronte fino alla fine in entrambi i casi. Nessun rilascio ordinario, nessun accesso al registro canonico e nessuna ammissione. Il banco dimostra che l'eredità esplicita può prolungare l'esclusiva oltre la vita del custode e del padre. Il testimone viene comunque creato nella finestra osservata. L'integrazione richiede una decisione sulla creazione sospesa, sulla ripresa e sui casi in cui l'applicazione o un discendente chiudano l'handle. La prova non qualifica PixInsight.

Riprodurre su DSG-Shared con Python isolato e collauda.py. Il banco verifica l'impronta del collaudo R18 sorgente e della candidata Lease e crea cartelle temporanee proprie. Le due repliche producono lo stesso riscontro.

[Eredità degli handle Windows](https://learn.microsoft.com/en-us/windows/win32/procthread/inheritance) · [Lista esplicita in Python](https://docs.python.org/3/library/subprocess.html#subprocess.STARTUPINFO) · [Creazione sospesa in Windows](https://learn.microsoft.com/en-us/windows/win32/procthread/process-creation-flags)

ARB e RQ hanno rieseguito indipendentemente lo stesso banco su DSG-Shared e ottenuto lo stesso rapporto. I due verbali attestano il collaudo isolato, con l'impronta del programma e del risultato. La RQ riporta anche l'impronta del verbale ARB. Le approvazioni tecniche non costituiscono un mandato operativo.
