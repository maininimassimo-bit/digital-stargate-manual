# BKL-046 DECam V4. Accesso ai processi dal servizio ristretto

Il servizio deve poter leggere l’identità dei processi originali e attenderne l’uscita. Il modulo prepara per il SID di `DSGDecamV4Operator` una sola regola con i diritti Windows `PROCESS_QUERY_LIMITED_INFORMATION` e `SYNCHRONIZE`. Accetta soltanto il processo chiamante o un suo figlio diretto nella stessa sessione interattiva. Prima della modifica verifica PID, FILETIME, sessione e DACL. Dopo la modifica rilegge le regole e verifica che le altre siano identiche.

Su DSG-Shared, un processo di prova e un token Windows con la restrizione del SID hanno verificato l’accesso prima e dopo la modifica. Il controllo ha respinto terminazione, scrittura in memoria, creazione di thread e modifica della DACL con il token ristretto. Ha inoltre respinto un’identità difforme, un processo fuori dalla relazione consentita e un processo uscito.

Il modulo va collegato ai punti di avvio dei processi del launcher e collaudato con il token effettivo del servizio in sessione 0. La prova non ha modificato processi o servizi di produzione, il registro canonico o PixInsight.
