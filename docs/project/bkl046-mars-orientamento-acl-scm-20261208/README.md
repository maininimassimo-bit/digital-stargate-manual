# BKL-046 · Permessi NTFS dell'ingresso SCM MARS/ZTF

Il verificatore distingue la cartella pending, dove il SID di logon del controller può pubblicare la richiesta, da consumed, riservata al servizio per la registrazione del consumo e soggetta ad amministrazione e SYSTEM. Per produzione verifica anche il percorso canonico e il proprietario Administrators. Il controllo confronta SID, maschere e flag e rifiuta ACL ereditate, regole eccedenti e collegamenti lungo il percorso.

In una replica NTFS su O: il token ordinario ha scritto e riletto la richiesta in pending. Windows gli ha negato la scrittura in consumed e WRITE_DAC sulle due directory e sulla richiesta. Il verificatore ha respinto una DACL di consumed con un ACE aggiuntivo per il controller. La proprietà amministrativa e il token di servizio ristretto non sono stati collaudati in questa esecuzione. Il servizio installato e le directory canoniche sono rimasti intatti.

Separatamente, RQ ha confermato il solo delta precedente in replica sul manifest SCM 08837f6aafb412998f898a985ad678fa102c7852a32b86439a6b1ac610e292b1. RQ ha verificato i 20 file, rieseguito il caricatore e riscontrato il rifiuto di claim e nonce errati e la cancellazione dell'attesa sulla pipe. Il riesame riguarda la qualifica tecnica in replica.
