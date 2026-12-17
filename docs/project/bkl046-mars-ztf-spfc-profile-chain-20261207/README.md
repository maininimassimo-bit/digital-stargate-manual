# BKL-046 MARS/ZTF — controlli XSPD durante SPFC nel candidato v7

Il chiamante PJSR richiede una ricevuta del profilo ZTF r prima della prima calibrazione. Al controllo di SPFC aggiunge una rilettura prima e una dopo l'esecuzione di ogni campo. Le riletture riportano la stessa impronta semantica, filtro e QE, e sono vincolate a fase, campo, invocazione, sessione, prenotazione, richiesta, nonce, descrittore e soggetto. Il chiamante conserva il controllo già richiesto dalle API del profilo per le curve selezionate.

Il banco esegue il chiamante esatto con il verificatore Python e replica una configurazione seguita da quattro riletture. Filtro diverso, sessione diversa, rilettura mancante e QE modificata dopo SPFC M20 arrestano la sequenza prima di MGC del campo interessato. I controlli Gaia e il protocollo Orion–M20 restano coperti dalla regressione. Due assemblaggi producono gli stessi byte e lo stesso risultato.

Le esportazioni del profilo e il comportamento di SPFC sono simulati. Il catalogo di fabbrica e il frammento ZTF usati per il confronto sono i file effettivi. Resta da collegare il padre che esegue le esportazioni durante la sessione nativa e da qualificare il launcher sotto R4. Nessuna ammissione canonica o esecuzione PixInsight.
