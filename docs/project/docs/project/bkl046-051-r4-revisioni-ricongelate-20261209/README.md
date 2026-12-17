# Sequenza delle revisioni per il pacchetto F06 rigenerato

`revisioni.cjs` accetta il percorso della directory delle ricevute e lo SHA-256 attestato del documento pubblico `COMMON-TRUST.json`. Richiama la consegna F06 verificata su DSG-Shared e riceve il documento comune da revisionare. Se l’attestazione F06 manca, restituisce lo stato di attesa prima di leggere le ricevute.

Il primo passaggio produce il testo per ARB. Dopo aver verificato la firma Ed25519 ARB sul documento comune e sul relativo manifest, lo strumento produce il testo per RQ con lo SHA-256 degli esatti byte firmati da ARB. Quando è presente anche RQ, verifica la firma indipendente e restituisce le impronte delle due ricevute. Le ricevute restano input del catalogo, che le verifica ancora durante la composizione. Il mandato di produzione e il controllo del registro rimangono prerequisiti per l’installazione.

Il collaudo ha completato la sequenza con chiavi di prova e ha respinto 12 casi, inclusi una firma storica, una firma emessa con la chiave sbagliata, un RQ privo di ARB e un riferimento alterato alla ricevuta ARB. L’esecuzione su DSG-Shared ha restituito `WAITING_FOR_OWNER_F06_MARKER`.
