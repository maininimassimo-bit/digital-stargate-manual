# BKL-046 MARS DECam — accesso al processo del servizio SCM

Il dispatcher candidato verifica che la richiesta firmata corrisponda al passaggio di consegne e alla prenotazione R4 prima di consentire al SID interattivo di interrogare e attendere il proprio processo. La concessione è limitata a PROCESS_QUERY_LIMITED_INFORMATION e SYNCHRONIZE. Il codice rilegge la DACL e rifiuta una regola preesistente difforme.

Il riscontro ACL usa un processo di prova e token ristretti Windows. Il riscontro del dispatcher verifica la compilazione e l'ordine dei passaggi nel sorgente. Restano da qualificare il pacchetto completo e l'interazione con il servizio reale in Sessione 0.
