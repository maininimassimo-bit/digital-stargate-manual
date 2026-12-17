# Ordine di congelamento della fiducia F06 e del coordinatore R4

Il soggetto tecnico F06 8d61bcba… fissa l'indice dei sorgenti Python. L'indice fissa il padre che contiene LAUNCHER_POLICY_HEX, con trust SHA-256 b22c9b31…. Quel digest coincide con il file review-only.invalid.json della candidata di dicembre, che dichiara DSG_OFFLINE_INVALID_AUTHORITY_SENTINEL. Invocando readTrust sul verificatore fissato dal soggetto, il file con l'impronta corretta viene respinto con F06_AUTHORITY_FIELDS. Il soggetto comune 83e9af4f… fissa a sua volta il soggetto F06 8d61bcba….

Il dossier di firma comune 83e9af4f… resta quindi un riferimento tecnico. Usarlo ora per raccogliere firme di produzione causerebbe una seconda raccolta dopo il cambio del trust. È possibile preparare in parallelo i ruoli e il trust comune.

1. Per l'operazione 05664aa9514d4debb235d72284e00693 la fonte autorizzata fornisce il trust F06 DSG_BKL051_F06_TRUST_V2, con quattro chiavi pubbliche Ed25519 distinte per ARB, RQ, Owner e supervisore, e l'impronta del documento di attestazione tramite il canale autenticato. Le chiavi private restano ai firmatari.
2. Ricongelare padre, indice Python, bootstrap e soggetto F06 con il trust verificato. Ricalcolare il soggetto comune con il nuovo soggetto F06 e ripetere le verifiche di collegamento.
3. Raccogliere ARB e poi RQ sui soggetti definitivi. Per F06 il grant Owner deve fissare anche le impronte del piano e dell'approvazione e legare entrambe le ricevute. La finestra temporale del grant va emessa quando i prerequisiti operativi consentono il run.
4. Verificare le configurazioni protette e chiedere ammissione al coordinatore prima di avviare PixInsight.

Il riscontro collega i byte già presenti e verifica il rifiuto offline. Nessuna configurazione di produzione è stata scritta.
