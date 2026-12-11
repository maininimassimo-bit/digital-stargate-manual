# BKL-046 MARS/ZTF v9 — emissione dei permessi Orion/M20

L'emittente verifica la radice attestata, le revisioni ARB e RQ, il mandato di deployment e il grant dell'operatore con lo stesso contratto del verificatore. Confronta la richiesta START_NATIVE con comando, slot e script custoditi prima di richiedere la firma. Per CLOSE_NATURAL rilegge l'originale e la catena terminale prima e dopo la firma. Una firma deve verificarsi con la chiave pubblica dell'operatore atteso. L'emittente consuma il permesso nella propria sequenza prima di restituirlo al verificatore, che ripete i controlli in un registro di consumo distinto.

I collaudi usano chiavi effimere e un vault di prova. Il caso nominale ha restituito due permessi verificabili. Comando e ricevuta estranei sono stati respinti, così come una discrepanza comparsa durante la firma, una chiave diversa e una seconda presentazione della medesima iscrizione. Il collaudo del ponte Python–Node è stato ripetuto con il verificatore aggiornato.

Resta da collegare l'emittente al vault del servizio ristretto, con le osservazioni protette del comando e della ricevuta effettivi. I test non generano una radice di fiducia di produzione, non avviano servizi e non richiedono l'ammissione R4.
