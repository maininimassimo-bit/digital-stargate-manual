# BKL-046 — Candidato integrato per il primo avvio osservato della sonda MARS

Il pacchetto v465 riunisce l'installazione della directory amministrativa, l'osservatore v463 e la verifica Win32 preventiva v464. Il manifest vincola 14 file. Viene usata una registrazione nuova della sonda v375, dopo aver verificato proprietario, ACL e byte del codice amministrativo. Il chiamante tiene gli handle aperti per tutta l'operazione e verifica anche l'eseguibile Python installato prima di invocarlo.

L'osservatore verifica il privilegio di lettura del token prima della creazione dell'intento. Acquisisce il PID in RUNNING, conserva l'handle fino all'uscita e limita il privilegio al thread. Il marcatore di invio e la ricevuta terminale sono esclusivi. In caso di errore o assenza della ricevuta si ispezionano i record conservati prima di riprovare. La prima prova rifiuta qualsiasi servizio o albero della sonda preesistente, anche se fermo.

Il collaudo con Windows PowerShell 5.1 ha combinato i 14 file reali in una replica NTFS e operazioni SCM simulate. Ha respinto ACL non conformi prima della registrazione, un servizio già presente, privilegio mancante prima dell'intento e un secondo avvio con intento persistente. La replica è identica. Gli 800 file della sonda v375 sono stati verificati con Inspect. Restano da qualificare la proprietà Administrators e il privilegio dentro il contesto elevato reale, oltre alla rilettura della ricevuta in Sessione 0. La candidata deve essere rivista prima del collaudo reale. La prova della sonda non comporta un avvio di PixInsight o un'ammissione R4.

