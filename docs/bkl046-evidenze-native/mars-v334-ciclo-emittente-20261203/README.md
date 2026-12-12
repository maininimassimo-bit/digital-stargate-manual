# BKL-046 · Ciclo di vita del firmatario MARS v334

L'invocazione archiviata ha creato la chiave Ed25519 dentro un processo Node monouso. Il comando usa assemble e non contiene esportazione della chiave privata. Gli undici file del pacchetto coincidono con il manifest e non contengono la chiave privata. Per il rinnovo il codice verifica la corrispondenza con la chiave pubblica originale. [Verifica della scadenza](../mars-v334-verifica-storico-20261203/README.md)

La lettura sotto blocco conferma acquisizione e record originale, senza disposizione amministrativa, tentativo di archiviazione o rilascio ordinario. La nuova emissione iniziale richiede un emittente attestato e il suo ancoraggio, oltre alla verifica delle firme ARB e RQ per lo stesso soggetto v334. Questo riscontro lascia il registro canonico invariato e non genera autorizzazioni.
