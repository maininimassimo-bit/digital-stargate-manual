# BKL-046 N11B · Registro della console PJSR

La documentazione installata di PixInsight descrive Console.beginLog() come avvio della registrazione in memoria con marcatura UTC per riga. Console.endLog() restituisce un ByteArray UTF-8. Il documento Console.html ha SHA-256 7e44442b060279653c4b9009f2e4a986f93088a29426b5e6c356cecc47fc60bd.

La candidata inizia la cattura dopo il primo controllo R4. Dopo le otto integrazioni, registra il marker finale con l'impronta della ricevuta numerica, svuota la console e termina la registrazione. Rilegge il registro e la ricevuta, quindi verifica di nuovo R4 prima di scrivere console-evidence.json. Il record associa le impronte alla prenotazione, al descrittore e alla ricevuta numerica. La cattura mantiene i due marker nella console visibile.

L'esecuzione di prepara.py richiede i percorsi di Node, del runtime numerico, del manifest R4, di una directory temporanea su O: e del rapporto da creare. Le dipendenze condivise sono quelle della candidata console-visibile con le impronte verificate dal codice. Il rapporto finale documenta 2 esiti positivi e 19 rifiuti. Node ha emulato il ByteArray e il comportamento di registrazione. Nessuna ammissione canonica e nessuna nuova esecuzione PixInsight.

Il supervisore dovra verificare che la finestra originale corrisponda al processo avviato, autenticare il binding e rileggere contenuti stabili e completi prima della chiusura. File.writeFile e File.writeTextFile sono usati nella cartella esclusiva del tentativo. La presenza di un file parziale, di una collisione o della sola ricevuta numerica lascia l'esito indeterminato. La struttura reale delle righe, la cattura della finestra e la verifica scientifica rimangono da provare sotto ammissione.
