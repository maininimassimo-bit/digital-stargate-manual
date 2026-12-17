# BKL-051 F06 · Rilettura dell'export del monitor

Il controllo per revisione confronta ciascun record dell'export con la dichiarazione temporale. Verifica sessione, sorgente, frequenza, configurazione, ancore e coppie di intervalli inizio/fine. Ogni coppia è legata allo slot e all'impronta dell'XISF. La catena integrata rilegge gli originali e verifica di nuovo i riferimenti. La configurazione è un'impronta attesa fornita separatamente.

Due esecuzioni del banco sintetico hanno verificato 288 coppie e quattro ancore. Sono stati respinti un fronte diverso, un record mancante, un'ancora diversa e una configurazione diversa, anche quando il banco ha ricalcolato l'impronta dell'export alterato.

Il formato JSON è una proposta per un export verificabile, con schema BKL051_F06_MONITOR_SESSION_EXPORT_REVIEW_V1. Non è stato osservato come formato nativo di un dispositivo. Per usarlo occorre ancora qualificare il produttore dell'export e la trasformazione dal formato fisico. Nessuna autenticazione del monitor, qualifica su camera o ammissione.
