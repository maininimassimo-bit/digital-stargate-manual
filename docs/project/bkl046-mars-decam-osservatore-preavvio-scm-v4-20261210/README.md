# BKL-046 MARS DECam — avvio dell'osservatore dal launcher

Il launcher avvia un osservatore Python nella sessione interattiva prima del servizio. L'osservatore verifica il processo padre e il SID locale. Concede al servizio i soli diritti di interrogazione e attesa sul proprio processo prima di restituirne l'identità. Dopo il collegamento al PID e all'ImagePath del servizio, apre la pipe e segnala che è pronta. La lettura della finestra avviene solo in risposta a una sfida. Per ciascuna risposta il canale rilegge l'osservazione locale dopo la firma.

Tre esecuzioni hanno verificato l'ordine di avvio, tre risposte firmate e confermate per esecuzione, il rifiuto di un PID incoerente e di un secondo collegamento. I processi e la pipe erano effettivi. Il servizio di prova era interattivo, i metadati della finestra erano simulati e la chiave era effimera.

Un collaudo ha rilevato un falso rifiuto dovuto alla granularità degli orologi Node e Python. Il relay candidato usa la tolleranza di 32 ms già ammessa dal protocollo e limita comunque la verifica a un massimo di 5 secondi. Una sfida scaduta viene respinta. Restano da qualificare la custodia installata e il servizio Windows ristretto effettivo in Sessione 0.
