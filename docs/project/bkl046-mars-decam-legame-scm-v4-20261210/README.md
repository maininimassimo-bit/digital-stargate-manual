# BKL-046 MARS DECam v4 · legame della pipe al servizio Windows

Il nuovo ponte, nel percorso di produzione, mantiene aperto il
servizio `DSGDecamV4Operator` con i soli diritti di interrogazione.
Verifica l'account virtuale, il SID di servizio ristretto,
l'avvio manuale, l'impronta esatta dell'ImagePath autorizzato
e il PID che SCM dichiara in esecuzione. Rilegge questi dati
mentre tiene gli handle dei processi e prima di confermare
ciascun mandato. Rifiuta esplicitamente l'ImagePath di
commissionamento attuale. L'impronta operativa attesa deve
provenire dal pacchetto di deployment revisionato.

Su DSG-Shared, due letture SCM hanno trovato il servizio reale
fermo, con PID zero e con l'ingresso di commissionamento.
Dieci controlli con dati di prova hanno verificato il rifiuto
di configurazione e stato difformi, incluso il cambio di PID
mentre il servizio è tenuto aperto. Il collaudo sulla named
pipe ha inoltre ripetuto i due mandati validi, il rifiuto
della firma alterata e il rifiuto del processo chiamante
estraneo.

Il banco sulla pipe ha operato con chiavi effimere nella
sessione interattiva. Il controllo SCM reale ha letto il
servizio fermo. Restano da verificare il ramo con processo
operativo in Sessione 0 e l'autorizzazione di produzione.
Nessun servizio avviato o riconfigurato, nessuna ammissione
R4 e nessun avvio PixInsight.

Per riprodurre usare `collauda-scm.py` con Python e
`collauda-pipe.cjs` con Node e il SID interattivo su DSG-Shared.
Tenere le precedenti dipendenze DECam v4 nei loro percorsi.
