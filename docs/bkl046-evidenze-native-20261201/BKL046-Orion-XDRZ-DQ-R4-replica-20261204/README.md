# BKL-046 · Custodia del testimone XDRZ in replica R4

Il collaudo esegue i byte verificati del coordinatore installato su DSG-Shared, su quattro registri temporanei separati. La funzione di inventario di PixInsight restituisce un elenco vuoto esclusivamente nella replica. La verifica del processo chiamante, del figlio originale, del filetime e dell'uscita usa la catena R4 reale e gli handle Windows. Il testimone è un processo Node che simula il corpo PJSR già congelato e rimane vivo finché il chiamante verifica i dati.

La ricevuta è associata alla richiesta, alla prenotazione, al piano e al processo confermato dal custode. Il piano, lo script, gli ingressi e la ricevuta sono protetti con handle di sola lettura che negano scrittura e cancellazione. Il valutatore ottiene la stessa impronta del piano dal chiamante e rilegge gli ingressi. Nella replica positiva il comando di rilascio arriva soltanto dopo l'uscita a zero del figlio verificato. Il tentativo di riaprire la ricevuta in scrittura durante la custodia è respinto.

| Caso | Esito |
|---|---|
| Ricevuta corretta con uscita a zero | R4 rilascia la prenotazione di replica |
| Rilascio mentre il figlio è ancora vivo | R4 respinge e conserva la prenotazione |
| Richiesta difforme | Il chiamante respinge, R4 conserva la prenotazione |
| Impronta della ricevuta difforme | Il chiamante respinge, R4 conserva la prenotazione |

Due esecuzioni hanno prodotto lo stesso manifesto di esiti. La rilettura prima e dopo ha verificato che i tre record canonici erano identici. Il collaudo non ha richiesto ammissione canonica e non ha eseguito PixInsight. Il risultato numerico è quello della simulazione. La qualifica grafica del testimone nativo, l'integrazione nel soggetto operativo revisionato e l'ammissione R4 restano aperte.

Per riprodurre, usare collauda.py con il runtime Python verificato, una directory di prova su O, il coordinatore installato, Node verificato, la radice dell'archivio H e il percorso di un file di esito nuovo.

[Corpo PJSR e legame numerico](../BKL046-Orion-XDRZ-DQ-PJSR-20261204/README.md)
