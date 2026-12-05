# BKL-046 · Identità dell'helper prima della consegna

Il lancio dell'helper deve precedere la produzione della consegna che ne contiene PID e FILETIME. Il modulo Node pubblica un annuncio esclusivo con un nonce dell'avvio. Il modulo Python verifica la parentela e gli istanti di creazione sui processi Windows e tiene aperti entrambi gli handle mentre il chiamante prepara la consegna. Il chiamante deve attendere la pubblicazione completa, con helper-ready.tmp assente, prima di leggere l'annuncio. Deve mantenere la verifica R4 ed eseguire la rilettura della consegna mentre gli handle sono ancora aperti.

Due esecuzioni indipendenti con un padre Node e un helper Node reali hanno prodotto lo stesso rapporto. Una seconda pubblicazione nello stesso percorso, un nonce estraneo, un FILETIME del padre errato, un PID privo della parentela richiesta e una modifica dell'annuncio durante la consegna sono stati respinti.

I moduli sono pronti per l'integrazione nell'host e nell'endpoint. Restano da collegare il bootstrap PJSR e la ricevuta nativa allo stesso descrittore e alla stessa prenotazione. Il collaudo ha usato processi testimone e un deposito isolato. Nessuna ammissione o esecuzione PixInsight.
