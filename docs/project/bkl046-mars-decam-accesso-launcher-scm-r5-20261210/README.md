# BKL-046 — Accesso del firmatario alla prenotazione R4

L'adattatore del launcher verifica PID, sessione e tempo di creazione del chiamante, del custode R4 e del padre scientifico dopo il legame FD3. Aggiunge ai soli tre oggetti processo i SID fissi del servizio di deployment e del servizio operatore. Per entrambi la maschera 0x101000 consente interrogazione limitata e attesa. Il codice verifica che le altre ACE siano conservate e rilegge l'identità di ciascun processo.

Il test Windows usa token di prova ristretti ai rispettivi SID e verifica che la sola maschera di osservazione sia concessa. Terminazione, creazione di thread, scrittura in memoria e modifica della DACL sono respinte. Anche un SID diverso e il riuso dell'identità di un processo terminato sono respinti.

Il collaudo di catena usa FD3, un registro in replica e processi testimone. Restano da qualificare la lettura del registro dal servizio di deployment in Sessione 0 e l'integrazione con l'emissione del mandato SCM. Nessuna ammissione canonica e nessun avvio PixInsight.