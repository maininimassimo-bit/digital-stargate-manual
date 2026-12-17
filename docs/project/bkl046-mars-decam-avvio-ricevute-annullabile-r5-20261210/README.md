# Annullamento del firmatario BKL-046 MARS DECam

L'ingresso amministrativo registra Ctrl+C e Ctrl+Break come richieste di annullamento. I controlli prima dell'avvio e durante l'attesa leggono il segnale. Prima dell'ingresso in StartService, l'attivatore ripristina la configurazione originale solo quando lo stato SCM coincide ancora con quello atteso. Dopo l'ingresso, conserva un esito trattenuto per l'ispezione e non cambia la configurazione di un servizio che può essere in esecuzione.

Il collaudo ha inviato entrambi gli eventi Windows a processi con una console isolata e ha verificato il journal NTFS prima e dopo l'ingresso simulato. Ha anche verificato il mantenimento dell'esito trattenuto per un'eccezione KeyboardInterrupt. Il test copre gli eventi di console, i controlli cooperativi e la registrazione. Le chiamate SCM mutanti sono simulate. L'abbinamento al runtime protetto e la verifica in Sessione 0 restano da eseguire.
