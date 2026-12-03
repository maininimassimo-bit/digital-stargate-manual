# BKL-046 — ricevuta DECam per la chiusura controllata

Il supervisore conserva gli identificativi NTFS e gli SHA-256 delle richieste e delle risposte dopo l’autenticazione sul processo originale. Emette la ricevuta terminale solo dopo che la sequenza ha verificato gli artefatti. Una nuova lettura verifica R4, custodia, identità dei file e byte prima di esporre la ricevuta al chiamante.

Il collaudo con il supervisore effettivo e il testimone Qt ha verificato la ricevuta valida, due errori di profilo e il rifiuto della sostituzione di una risposta o della ricevuta stessa con un altro file dagli stessi byte. Il test usa un’ammissione e dati scientifici simulati. Nessun avvio PixInsight, chiusura grafica, rilascio del registro canonico o qualifica scientifica.

L’argomento per il collaudo è lo ZIP relativo della banda DECam r, seguito dal catalogo Filtri XSPD installato.
