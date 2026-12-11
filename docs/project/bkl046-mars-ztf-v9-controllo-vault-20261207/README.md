# BKL-046 MARS/ZTF v9 — transazione tra osservatore e vault

La transazione chiede a un osservatore indipendente di attestare i byte esatti del permesso in attesa. Il vault verifica la dichiarazione prima di leggere la chiave e di nuovo prima di restituire la firma. I record R4 vengono riletti prima e dopo l'attesa dell'osservatore e dopo la firma. L'istanza accetta una sola coppia START_NATIVE e CLOSE_NATURAL in quell'ordine. Un rifiuto chiude l'istanza alla firma successiva.

Il collaudo ha usato un processo osservatore Node distinto con chiave effimera, DPAPI CurrentUser e una verifica separata delle firme dell'operatore. Sono stati respinti chiusura prima dell'avvio, ripetizione del permesso, comando modificato, perdita dell'ammissione e uso dell'osservazione di avvio per la fase di chiusura. Nei casi di comando modificato, perdita dell'ammissione e osservazione della fase sbagliata il blob non è stato letto.

Restano da qualificare il canale con l'osservatore protetto su SCM, il token ristretto effettivo e la fiducia di produzione. Il collaudo non ha usato il registro canonico, non ha avviato il servizio di produzione e non ha aperto PixInsight.
