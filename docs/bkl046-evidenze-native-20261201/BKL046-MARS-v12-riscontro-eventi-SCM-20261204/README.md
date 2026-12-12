# BKL-046 MARS v12 · Riscontro passivo nel registro Windows

Il registro System conserva eventi precedenti alla prenotazione corrente. L'analisi usa la data UTC letta da active.json e rilegge l'impronta del record dopo la raccolta. I quattro eventi del Service Control Manager riferiti all'emittente sono del 2 dicembre. Comprendono l'installazione e tre cambiamenti del tipo di avvio. Tutti precedono la prenotazione v12 del 3 dicembre alle 13:45:37 UTC. Nei sei eventi SCM successivi non compare l'emittente e non risultano eventi 7036 neppure per gli altri servizi nella finestra.

Il servizio risulta fermo, con avvio manuale e PID zero. La ricevuta di rilascio risulta assente. I log riletti non forniscono prova di esecuzione o attestazione dell'emittente per v12. L'assenza di un evento non prova che nessuna esecuzione sia avvenuta. Resta necessario il riscontro amministrativo dei record di output protetti con il lettore gia predisposto.

Due letture hanno prodotto lo stesso rapporto. Nessuna modifica al registro R4, alla configurazione del servizio o allo stato di PixInsight.
