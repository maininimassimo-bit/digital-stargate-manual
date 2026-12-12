# Lettura della ricevuta di recupero MARS

Il lettore riceve il descrittore approvato, l'impronta terminale fissata dal chiamante e i tre record da una lettura sotto custodia. Controlla che il marker, il terminale, la ricevuta legacy incorporata e l'output della sonda appartengano allo stesso tentativo e alla stessa prenotazione. Controlla l'identità di processo e l'ordine temporale. Il risultato attesta il collaudo del servizio senza ammissione canonica o avvio di PixInsight.

Il collaudo usa il writer v487 e il validatore legacy estratto dal pacchetto v465, entrambi verificati per SHA-256. La prova passa dati sintetici al validatore e usa le due serializzazioni JSON reali, con e senza spazi. Sono respinti un hash terminale diverso, la sostituzione del marker, il cambio di PID, la modifica del risultato e le chiavi duplicate.

L'adattatore da revisionare deve fornire le letture protette e fissare il descrittore e l'impronta terminale a partire da fonti indipendenti dai file verificati. Il collaudo in questo pacchetto non esercita SCM o la rilettura live della sonda.