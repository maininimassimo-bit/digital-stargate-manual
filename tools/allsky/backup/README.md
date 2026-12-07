# Snapshot di configurazione Allsky

Copia del produttore di backup usato sul Raspberry il 7 dicembre 2026, non un ripristinatore automatico. Richiede il layout Allsky e i privilegi locali autorizzati. [Perimetro, separazione privato/pubblico, download e limiti](../../../docs/operations/allsky-configuration-backup.md).

Produce un archivio privato con configurazione e credenziali locali e un export pubblico separato tramite allowlist/sanificazione. Non versionare mai il privato o gli stati dei candidati. I database sotto config sono acquisiti tramite API SQLite; i due settings mantengono il relativo hardlink quando presente. Include codice/unit della revisione manuale ma non candidati o registro delle decisioni. Non ferma servizi, non aggiorna Allsky e non esegue un ripristino.

Ogni nuovo export richiede verifica dei manifest e un controllo di riservatezza prima della pubblicazione. Un successo dei checksum non dimostra un ripristino integrale riuscito. Il timestamp `meteor_manual_review.new_after` nel metadata rappresenta l’attivazione autorizzata del 24 novembre e non una finestra scorrevole.

Dal 7 dicembre include anche pagina/menu Pegasus, i tre moduli Python, unit dedicata e directory drop-in di allskyperiodic; la allowlist pubblica conserva le copie sanificate e sostituisce il percorso USB persistente con `__PRIVATE_SERIAL_DEVICE__`. Database e audit di telemetria Pegasus restano esclusi. La configurazione software non equivale alle impostazioni EEPROM o alle potenze correnti del controller. Nessun comando di riavvio hardware è eseguito dal tool.


Lo snapshot delle 20:56:13 del 7 dicembre comprende anche `pegasus_indoor.py` e una cartella `portal-source` con sei sorgenti pubblici dell’integrazione, fissati al commit `ccea77c6b9ee8f064fe6d2722725439c077973e1`. Prima della cattura preparare la cache locale `portal-integration-source-20261207` nell’archivio privato Raspberry, con i sei percorsi e il manifest corrispondenti: il produttore verifica allowlist e SHA-256. La cache si ricostruisce dal repository pubblico alla revisione indicata oppure dal `portal-source` di uno snapshot verificato, senza consultare credenziali. Il pacchetto non è un checkout completo del portale. Il JSON pubblico delle misure non è acquisito.

La configurazione HTTPS completa resta privata; l’export aggiunge soltanto `lighttpd/indoor-cors.conf.example`. La lettura SQLite Pegasus usata dal collettore non comporta l’inclusione del database storico. Il tool non apre una porta seriale e non invia comandi alla Powerbox.
