# BKL-051 M51 · Custodia dei due flussi F06 nel banco offline

I 32 eventi della traccia M51, 25 del flusso base e sette del flusso delle coppie, sono stati rigiocati nelle mailbox private del pacchetto F06. I due canali e i due journal originali del banco hanno scritto e riletto 226 file. L'audit ha verificato richieste, risposte, ACK, marcatori e ordine dei due flussi. Due esecuzioni hanno prodotto lo stesso archivio di 227 membri, incluso il manifest.

L'audit ha respinto una risposta base alterata, un ACK delle coppie alterato, un marcatore di commit con dati e un file in più. Il selettore finale ha inoltre respinto un oggetto che presentava soltanto il rapporto di audit, privo dell'identità del supervisore originale. L'audit e il confronto numerico sono prerequisiti separati nel percorso F06. Un audit valido della replica non conferisce autorità di selezione, chiusura o esecuzione nativa.

Il banco non ha richiesto ammissione R4. L'archivio privato su K conserva la replica verificabile. L'archiviazione della prova PixInsight resta da verificare sul supervisore originale della futura esecuzione ammessa.
