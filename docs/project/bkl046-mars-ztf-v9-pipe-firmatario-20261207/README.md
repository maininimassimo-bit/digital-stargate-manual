# BKL-046 MARS/ZTF v9 — canale Windows del firmatario

La named pipe locale viene creata con un descrittore esplicito, un solo listener e accesso limitato al servizio e al client previsti. Il server confronta il PID del client ottenuto dal kernel con l'handle tenuto dal controllore. Il client verifica allo stesso modo l'identità del server. Entrambi rileggono lo scope R4, usano operazioni a tempo limitato e verificano l'ordine START_NATIVE e CLOSE_NATURAL. Ogni risposta include l'impronta della richiesta e il server attende la rilettura dell'ultima risposta. Il client consegna le buste al verificatore delle firme.

Il collaudo ha usato una pipe reale con processi Windows distinti nello stesso account di prova. Ha respinto client e server diversi da quelli attesi e ha impedito la seconda richiesta quando è cambiata la prenotazione osservata dal client. I corpi di risposta erano sintetici. Le prove precedenti qualificano separatamente firme, osservatore e DPAPI.

Resta il collaudo della stessa pipe tra il servizio SCM con token ristretto effettivo e il processo padre in sessione interattiva. Il registro canonico e PixInsight restano fuori dal collaudo.
