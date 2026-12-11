# BKL-046/BKL-051 — prova isolata del controllo F06 sulla bozza comune R18

Il coordinatore installato e la bozza R18 accettano la prenotazione F06 ordinaria nel registro di prova. La candidata F06 tecnica la rifiuta prima di creare il registro o interrogare l'inventario. Ne segue che il disallineamento riguarda il comportamento, oltre ai pin di CURRENT.json.

La copia isolata di R18 conserva il controllo esatto della candidata F06. Rifiuta entrambi gli ingressi F06 provati prima di accedere allo stato. Le operazioni di controllo BKL-046, BKL-049 e BKL-051 fuori da F06 mantengono il proprio comportamento, compresa la trattenuta dopo un errore simulato del padre. I nove casi sono stati ripetuti con byte identici per codice proposto e riscontro.

SHA-256 del coordinatore proposto 3f6e90040fb5aee67d060a822bd947a93743ff6a52ae0601e29c2725639970de. La prova copre il blocco all'ingresso del percorso ordinario. Restano da qualificare insieme il percorso F06 con custodia, il controllo dell'archivio R18 e il binding del launcher sul pacchetto completo. Nessuna autorizzazione di produzione, nessun accesso allo stato canonico da parte della prova e nessun avvio PixInsight.

Riproduzione con verifica.py, passando i percorsi dei tre coordinator.py indicati dalle impronte del riscontro e una directory di uscita già creata fuori dal registro canonico. Le prenotazioni di prova sono create in directory temporanee isolate.
