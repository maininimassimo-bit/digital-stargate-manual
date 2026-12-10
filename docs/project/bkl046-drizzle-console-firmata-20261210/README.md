# BKL-046 Drizzle. Console firmata su DSG-Shared

Il lettore del pacchetto v5 ha respinto due acquisizioni reali della finestra WinForms testimone con `CONSOLE_TEXT_NOT_IN_OBSERVED_ACCESSIBILITY`. Il marcatore completo era disponibile nell'albero come valore del campo di testo. I campi `document_text` e `selected_text` erano assenti.

Il lettore proposto riconosce il marcatore come valore integrale di un solo campo di testo con l'etichetta attesa. La prova ha associato il marcatore valido alla ricevuta e alla cattura della stessa finestra, respinto il riuso della richiesta e respinto sia il marcatore alterato sia il controllo con etichetta inattesa. I processi testimone si sono chiusi regolarmente.

Il collaudo usa chiavi effimere, ricevuta fittizia e stati simulati del motore. La candidata v5 resta intatta. Per integrare il lettore serve qualificare il controllo della console PixInsight e revisionare il nuovo pacchetto. Nessuna ammissione R4 era richiesta per il testimone e PixInsight è rimasto chiuso.

Per ripetere su DSG-Shared con il provider Windows Sky già attivo, importare `probe` da `prova.mjs` e chiamarlo con `sky`, l'ID della sessione interattiva e `false` per il lettore v5 oppure `true` per la proposta. Il test richiede il pacchetto v5 e l'eseguibile testimone con le impronte fissate nel codice.
