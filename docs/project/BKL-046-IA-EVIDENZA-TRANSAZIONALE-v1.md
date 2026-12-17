# BKL-046 — Ricevute IA ed evidenze nella stessa transazione

Il collaudo combina il registro SQLite delle risposte v1 e il verificatore quantitativo del pilota. Ogni registrazione aggiunge in una sola transazione la ricevuta della risposta e il corrispondente esito consultivo dalle misure. Il legame contiene le impronte di richiesta, evidenza, risposta del modello e verdetto consultivo. Per il replay si usa l'impronta della risposta come identificativo locale, poiché le risposte locali archiviate non hanno un ID di provider.

Sono state registrate e rilette 36 coppie di ricevute, incluse tutte le 12 astensioni. Con un secondo lettore, la coppia non confermata è rimasta invisibile. Due arresti controllati di processi di prova, dopo il primo inserimento e dopo entrambi prima del commit, hanno lasciato il registro nel medesimo stato. Dopo il riavvio del processo di prova, l'ultima coppia è stata registrata una sola volta.

Sono stati respinti richiesta riusata, risposta riusata, evidenza alterata, esito sconosciuto, flag di autorizzazione e modifica o cancellazione via SQL della ricevuta consultiva. Un esito sconosciuto fa annullare anche la scrittura della risposta. Le chiavi esterne e il controllo di integrità SQLite risultano validi. Due ricalcoli producono lo stesso rapporto.

Il collaudo riguarda una copia temporanea su DSG-Shared. L'esito consultivo può essere registrato anche in presenza di disaccordo con la proposta del modello. Nessuna azione è autorizzata. Restano da qualificare la provenienza autenticata nel workflow effettivo, la custodia del registro operativo e la validazione su unità indipendenti. Nessuna migrazione operativa, chiamata a provider o prova PixInsight. [Verifica della sufficienza delle evidenze](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/20af3ca834691c1ca3baec5b38f9e19081252272)

Per replicare, eseguire collauda.py con la cartella del fascicolo, la radice degli archivi su H e un percorso nuovo per il rapporto. Il programma verifica i due archivi in ingresso per SHA-256 prima di creare il database di prova.

Rapporto SHA-256 `29fccacdd052b1407fdd0033fccb924bb8fad21dca30390ca01797658c249dbe`. Fascicolo `BKL046-IA-evidenza-transazionale-v1.zip` verificato su H fisico. SHA-256 `99f96f94ec3adfcc91034b2d8c1d9fc0b71bcea2cd66cc4ab6aecf7a5e574ea7`.
