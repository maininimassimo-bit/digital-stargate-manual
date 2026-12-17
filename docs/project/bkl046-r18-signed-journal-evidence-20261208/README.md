# BKL-046, attestazioni distinte per il recupero del journal R18

Il banco firma con due chiavi Ed25519 effimere. La firma di preparazione vincola le identità NTFS, il record preparato, lo slot di consumo e il processo originale. La firma di ritorno vincola la ricevuta e l'impronta dell'attestazione di preparazione. Il verificatore riceve separatamente l'impronta della policy e il contesto atteso, con prenotazione, operazione, piano, boot e nonce. Usa le funzioni di serializzazione, parsing e verifica firma rilette dai byte fissati del verificatore R18.

Dei 14 casi, undici vengono respinti prima di avviare il classificatore NTFS. Le ragioni comprendono policy alterata, riuso della stessa chiave per due ruoli, firma estranea, ruolo errato, cambio di prenotazione, boot, nonce o piano, collegamento alla preparazione errato e chiavi JSON duplicate. Nel caso valido il classificatore riconosce il ritorno registrato. Se la firma di ritorno manca, l'esito resta indeterminato. Anche una firma valida su una ricevuta con impronta diversa dai byte su disco lascia l'esito indeterminato. Ogni lettura mantiene la prenotazione trattenuta e le prove conservano i byte del journal.

Le chiavi vengono generate in memoria dal banco e rimangono nel processo di prova. Restano da qualificare la custodia distinta delle chiavi operative, la provenienza dell'impronta di fiducia e del contesto, le ACL, il canale del launcher e la gestione delle attestazioni dopo riavvio. Nessuna ammissione canonica o esecuzione PixInsight.

Riprodurre su DSG-Shared con Node del firmatario ed eseguire collauda.cjs. Il banco usa il lettore Python di recupero già fissato per impronta. Due esecuzioni con nuove chiavi effimere hanno prodotto lo stesso riscontro aggregato.

[Verifica Ed25519 in Node.js](https://nodejs.org/api/crypto.html#cryptoverifyalgorithm-data-key-signature-callback) · [Lettore NTFS in sola lettura](../bkl046-r18-recovery-evidence-custody-20261208/README.md)

ARB e RQ hanno riprodotto i quattordici casi da copie indipendenti in DSG-Shared. I verbali fissano le impronte del banco e del rapporto. RQ fissa inoltre quella del verbale ARB. Il launcher operativo dovrà legare anche il percorso e l'impronta del runtime a una configurazione autenticata.
