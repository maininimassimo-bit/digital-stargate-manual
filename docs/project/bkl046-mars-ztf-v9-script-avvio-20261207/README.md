# BKL-046 MARS/ZTF — assemblaggio dello script di avvio v9

Lo script di una prenotazione incorpora in una sola unità PJSR la libreria v9, l'adattatore della consegna, il client della conferma del padre e il componente host identificato dall'impronta attesa. L'assemblatore controlla l'origine O, l'impronta del piano e l'indirizzo derivato dal nonce, rifiuta direttive di inclusione e restituisce lo SHA-256 dei byte da consegnare al launcher. Il client della conferma fornito nello stesso sorgente è quello usato dall'ingresso.

Il banco esegue dieci casi con un host di laboratorio. Produce gli stessi byte a parità di ingressi e verifica che lo script con le librerie PJSR effettive raggiunga il controllo degli ingressi dopo la conferma. Rifiuta, tra gli altri casi, inclusioni esterne, sorgente diversa, ricevuta alterata e piani modificati. File API, pipe e stadi scientifici sono simulati in questo banco. PixInsight è rimasto chiuso.

Lo script prodotto dal banco incorpora un host di laboratorio. Restano da congelare gli hook PJSR di produzione, collegare l'impronta dello script al mandato e alla custodia del launcher, collaudare SCM e ottenere ARB, RQ e ammissione R4 per il pacchetto completo.
