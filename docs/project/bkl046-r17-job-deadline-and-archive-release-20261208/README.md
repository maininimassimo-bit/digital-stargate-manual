# BKL-046 · Scadenza condivisa durante il rilascio R4

Il custode candidato crea il job Windows e fissa il budget alla presa in carico del padre. Il padre riceve il job e l'origine del budget su FD4, conferma su FD5, crea il testimone sospeso nel job e cede il proprio handle prima di riprenderlo. Il custode mantiene il job e osserva UTC e contatore monotono. La verifica del budget avviene anche dopo la presa in custodia dell'archivio, subito prima della ricevuta e subito prima di disporre la cancellazione del record attivo.

| Caso | Record attivo | Ricevuta | Conferma al chiamante |
| --- | --- | --- | --- |
| Budget vivo, prova valida, padre uscito a zero | Assente | Presente | Sì |
| Scadenza iniettata prima di scrivere la ricevuta | Intatto | Assente | No |
| Scadenza iniettata dopo la ricevuta e prima di disporre la cancellazione | Intatto | Presente | No |

I tre casi attraversano la risposta finale del padre, il custode candidato e il registro isolato. Entrambe le scadenze fanno conservare i byte originali del record attivo. Il chiamante rifiuta il reinvio del comando. La prova inietta un avanzamento del contatore alla transizione indicata e usa gli handle NTFS e Windows Job reali. La frontiera osservata è il controllo prima della chiamata di disposizione, senza garanzia di atomicità tra l'orologio e quell'operazione del kernel.

La factory del custode è un punto di collegamento interno esercitato dal banco. Il CLI di produzione continua a richiedere composizione e autenticazione della durata nel piano prima di collegarla. Lo snapshot e le fasi scientifiche precedenti sono di prova. Nessun accesso al registro canonico, nessuna ammissione di produzione e nessun avvio PixInsight.

Riproduzione su DSG-Shared, da copia estratta, con Node del runtime Codex:

    node banco.cjs replica.json O:\dsg-shared-runtime-v3