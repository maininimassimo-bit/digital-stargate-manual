# BKL-046 · R17-02 · Conferma e perdita della risposta Node

DSG-Shared, replica NTFS. Il banco esegue il modulo Node OwnedCommonAdmission del launcher persistente, l'adattatore del soggetto comune R18 R2, il passaggio originale FD3/FD4/FD5 e il custode Python R18 R2. L'uscita a zero del padre è reale. Il trasporto che dichiara il completamento scientifico è simulato. Il callback di autenticazione delle sorgenti è un adattatore del banco che verifica SHA-256 dei byte consegnati. Licenze, firme di produzione e PixInsight restano fuori dal banco.

| Caso | RELEASE inoltrati | Confermato da Node | Attivo dopo il custode | Ricevuta |
| --- | ---: | --- | --- | --- |
| Ordinario | 1 | Sì | Assente | Presente |
| Risposta persa dopo il rilascio | 1 | No, errore conservato | Assente | Presente |
| Cancellazione fallita dopo la ricevuta | 1 | No, errore conservato | Presente | Presente |

Per tutti i casi il secondo tentativo locale è stato respinto e il contatore sullo stdin del custode è rimasto a uno. Nei due esiti senza conferma, il modulo Node non ha letto la ricevuta né promosso la propria uscita a rilascio confermato. L'osservatore di replica ha verificato prenotazione e uscita a zero nella ricevuta e la presenza o assenza dell'attivo. Il caso con risposta persa inietta la perdita all'emissione della conferma. Il caso con errore di cancellazione inietta il guasto prima di eliminare l'attivo. Il banco precedente verifica inoltre i sei casi di manomissione dei record dopo l'uscita del padre.

Questo riscontro copre l'edge del rilascio sul canale effettivo Node/Python. L'esito incerto richiede riconciliazione verificata sotto lock se si presenta in produzione. Per qualificare l'intero launcher restano il flusso scientifico reale, la provenienza delle approvazioni operative e le revisioni.

Ripetere da una copia estratta su DSG-Shared, con Node e il runtime Python del firmatario:

    node banco.cjs riscontro-ripetizione.json O:\dsg-shared-runtime-v3

La generazione del banco è ripetibile con prepara-banco.py. Il banco verifica anche la funzione di pubblicazione FD3 del padre R17 nel percorso di prova fissato sul volume O:. Registro canonico e PixInsight fuori dalla prova.
