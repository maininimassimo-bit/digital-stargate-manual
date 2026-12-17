# BKL-046 · Emittente dei permessi della sonda MARS/ZTF

Il modulo collega l'osservatore indipendente, il vault e il bridge che emette i tre permessi di avvio, chiusura e rilascio. Il servizio previsto usa il SID ristretto, il vault DPAPI già vincolato e una pipe locale limitata ai due principal. Il padre originale e l'osservatore sono distinti e legati alla prenotazione corrente.

Il collaudo ha esercitato il flusso con la finestra Qt testimone e R4 in replica. L'osservatore ha firmato la verifica, il vault di prova è stato letto tre volte e il rilascio è stato verificato. L'alterazione del frame ha impedito il rilascio. Le coordinate derivate appartengono alla replica. La prima esecuzione è terminata al timeout di preparazione del testimone. Una nuova esecuzione con attesa di preparazione estesa ha completato il flusso.

La configurazione del registro servizi punta ancora al programma di commissioning. L'impronta incorporata coincide con la copia verificabile di quel programma. Il servizio è fermo e disabilitato. Il file protetto installato e la chiave privata non sono stati letti. Restano da qualificare e revisionare l'ingresso SCM operativo e il pacchetto completo, con fiducia e ammissione reali.
