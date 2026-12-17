# Riscontro ARB e correzioni dell'installatore R3

ARB ha bloccato una nuova esecuzione dell'installatore del commit 8aa4414fd895dffe3352f889c0aa540e2637bc63. Il collaudo storico resta evidenza per le sole otto fasi di replica effettuate. I rilievi riguardano il buffer C# compilato, l'ambiente Node amministrativo, il recupero SCM dopo arresto improvviso e la verifica di identita e ACL prima del cleanup.

La variante v2 verifica il medesimo buffer C# che passa al compilatore e rifiuta un tipo omonimo precaricato. Node amministrativo viene eseguito con il solo ambiente Windows necessario. Il collaudo senza elevazione ha confermato che NODE_OPTIONS del chiamante non viene propagato. La variante contiene anche la verifica finale delle firme mediante il verificatore reale della sonda prima della rimozione della replica. Tale verifica non e ancora stata esercitata in Sessione 0.

Questo commit contiene il delta rispetto ai file del collaudo storico. La variante non e stata avviata. Le modifiche per il journal di recupero e la rimozione basata su identita e ACL restano da completare e sottoporre a nuovo ARB.
