# BKL-046 MARS/ZTF — adattatore Gaia candidato per il padre

L'adattatore riceve l'identità già verificata del tentativo e le attese del launcher. Controlla richiesta, prenotazione, sessione, invocazione, nonce, descrittore, soggetto, i due profili a 8 bit e i conteggi dei 17 coni nel loro ordine. Crea la ricevuta con apertura esclusiva, legge l'identità dall'handle di creazione e la consegna alla custodia NTFS del tentativo. La custodia deve rileggere i byte e restituire il pin prima di SPFC.

Il banco esegue il modulo esatto con il candidato PJSR v5 e la pipe Node–Python. Il caso nominale mantiene il blocco in scrittura fino all'uscita del Node originale. I casi con richiesta o nonce diversi, ricevuta già esistente, contenuto alterato e ammissione assente si fermano prima di SPFC. Due esecuzioni hanno prodotto gli stessi byte. Profili Gaia, risultati scientifici e ammissione restano simulati.

Per integrare il modulo, il padre deve fornire la radice protetta della prenotazione, la verifica live R4, la lista di cataloghi vincolata al launcher, il registro delle identità create e la custodia con il ruolo gaiaObservation. Questo pacchetto è candidato alla composizione e alla revisione del launcher nativo. Nessuna ammissione canonica o esecuzione PixInsight.
