# BKL-046 · Risposta formale del padre API-probe e rilascio R4 in replica

Il collaudo aggiunge due casi ai cinque già verificati. Node crea direttamente il processo Python con FD3. I moduli installati probe_parent_run, probe_transport e probe_runtime_bridge, verificati per SHA-256, pubblicano PID e FILETIME, ricevono le richieste su stdin e producono le risposte su stdout. Il custode R4 usa un registro isolato. [Cinque casi precedenti](../api-probe-r4-node-windows-v2-20261203/README.md)

Con la sequenza status, prepare, release ed exit il codice del padre produce la risposta formale con parentExit0Eligible e termina a zero. Il client riceve la risposta sulla pipe del processo associato al custode. R4 rilascia e il client rilegge la ricevuta. Nel caso negativo, exit dopo il solo status viene respinto dal dispatcher e R4 mantiene la prenotazione di prova.

La fabbrica scientifica e le sue transizioni sono rappresentate da una fixture, e il retainer di prova termina con codice 73 invece di mantenere il processo in attesa. Il collaudo copre il protocollo e la custodia su processi reali, mentre l'uscita nativa scientifica resta da eseguire. Due replay identici su DSG-Shared, registro canonico invariato e nessun avvio PixInsight.

Riproduzione come nella serie precedente, sostituendo verifica.cjs e win32.py con questi file. I tre moduli Python devono corrispondere alle impronte in win32.py.
