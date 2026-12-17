# BKL-046 — Avvio osservato e ricevuta della sonda MARS

Il candidato conserva la registrazione e l'intento a uso singolo di v418. Delega l'avvio al processo amministrativo protetto, che controlla gli hash dei componenti, attende il via libera dell'osservatore v460 e registra un marcatore esclusivo su NTFS prima di contattare SCM. In seguito acquisisce la rilettura indipendente v390, lega la prova terminale all'intento tramite v429 e pubblica la ricevuta con creazione esclusiva e conferma delle ACL. Un avvio dall'esito incerto lascia il marcatore in sede e blocca un nuovo tentativo.

Su DSG-Shared, un processo testimone ha scritto il risultato di prova sotto osservazione. Il collaudo ha usato FileTime reali e uno stato SCM simulato. Ha respinto una sonda non pronta, la perdita dell'osservazione, la sessione ordinaria, l'intento alterato e la rilettura difforme. Un secondo tentativo dopo un invio è stato respinto, anche quando mancava la ricevuta finale. Verifica e replica coincidono.

La versione candidata di PowerShell è stata provata in Windows PowerShell 5.1. Ha verificato gli 800 file sorgente e ha respinto l'avvio dal token ordinario. La directory amministrativa del candidato va ancora allestita e verificata con proprietà Administrators. Restano la revisione indipendente del pacchetto amministrativo e l'esecuzione della sonda reale in Sessione 0. Nessuna registrazione, riconciliazione o ammissione PixInsight è avvenuta in questo incremento.

