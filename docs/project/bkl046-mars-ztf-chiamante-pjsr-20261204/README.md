# BKL-046 MARS · Chiamante PJSR del tentativo scientifico

Il chiamante collega la libreria PJSR alla sequenza del soggetto Orion/M20. Vincola i due FITS codificati per impronta, passa al custode i risultati nativi e verifica l'ammissione prima e dopo gli stadi. M20 può iniziare dopo la conferma della prova Orion e la ricezione del consenso sul canale del tentativo. Il chiamante verifica di nuovo il consenso prima di SPFC, MGC e raccolta terminale M20.

Due repliche hanno eseguito in Node la sequenza e il protocollo di ricevute del bundle esatto. L'host PixInsight, il custode e il trasporto sono simulati in questo collaudo del chiamante. Sette scenari anomali hanno fermato la sequenza. I controlli coprono prenotazione assente, ingresso modificato, riferimento MGC errato, custodia Orion assente, autorizzazione M20 alterata o perduta e conservazione dell'errore originale anche se la chiusura del canale fallisce.

Il chiamante è monouso. Le funzioni del custode devono provenire dalla catena approvata. Il suo caricamento non avvia PixInsight o un tentativo. Restano da attestare le operazioni del padre e il loro legame al launcher firmato e al coordinatore canonico. Nessuna esecuzione nativa o ammissione R4. [Libreria PJSR assemblata](../bkl046-mars-ztf-bundle-pjsr-20261204/README.md)
