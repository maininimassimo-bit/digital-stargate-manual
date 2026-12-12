# BKL-046 · Ispezione del nuovo pacchetto v334

Con chiavi di prova, l'emettitore v334 crea un pacchetto di prima emissione. Il suo rinnovo viene firmato da un secondo processo che riapre la chiave protetta con DPAPI. Separatamente, l'installatore v334 originale in modalità Inspect legge e verifica gli undici file del nuovo pacchetto iniziale prima che scada. [Rinnovo di prova](../mars-v334-emittente-dpapi-lab-20261203/README.md)

Lo stesso installatore respinge il pacchetto iniziale con l'impronta di fiducia storica al posto della nuova, l'emissione operativa storica ormai scaduta e una copia di prova il cui file di emissione è stato alterato. La destinazione protetta era assente prima e dopo. I file e le chiavi di laboratorio sono stati rimossi.

Per la prima installazione il verificatore dell'installatore legge issuance.json dal pacchetto e ne verifica la validità corrente. Il rinnovo separato è verificato dall'esecutore dopo l'installazione. Restano da attestare l'emittente operativo e il suo ancoraggio, produrre un pacchetto iniziale valido e applicare l'installazione protetta. Due prove hanno prodotto report identici. Nessuna modifica al registro canonico.
