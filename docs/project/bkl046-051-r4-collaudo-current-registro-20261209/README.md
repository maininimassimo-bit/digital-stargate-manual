# Ripresa R4 tra registro Windows e CURRENT.json

Su DSG-Shared, un processo di prova acquisisce il blocco esclusivo della replica NTFS, imposta l'attributo di sola lettura sullo stesso oggetto e scrive `RegistryIdentity` in una chiave isolata sotto `HKCU`. Dopo `FlushKey`, il processo segnala il punto raggiunto e viene terminato prima di pubblicare `CURRENT.json`.

Un nuovo processo verifica il rifiuto del `CURRENT.json` precedente, il rifiuto di un valore con tipo errato e il persistere della protezione del blocco. La ripresa verifica identità e contesa sotto blocco esclusivo, pubblica il `CURRENT.json` atteso nella replica e controlla la corrispondenza con il valore del registro. La chiave temporanea viene poi rimossa. Due esecuzioni hanno prodotto lo stesso riscontro.

La prova copre l'arresto del processo con scrittura reale in `HKCU` e sostituzione di file su NTFS. Restano da qualificare la pubblicazione sotto `HKLM` nel contesto autorizzato e gli effetti di un'interruzione di alimentazione. Il registro canonico R4 e la configurazione di produzione sono rimasti intatti. Nessuna ammissione richiesta.
