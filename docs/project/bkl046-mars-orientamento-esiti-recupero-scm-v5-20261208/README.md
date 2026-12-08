# Recupero delle interruzioni SCM R3 su DSG-Shared

Tre arresti effettivi del processo controller sono stati riconciliati. Il primo e avvenuto dopo Register e prima dell'aggiornamento dell'elenco in memoria. Il secondo e avvenuto dopo l'aggiornamento dell'ImagePath al ruolo di firma e prima dell'aggiornamento dell'elenco in memoria. Il terzo e avvenuto dopo che StartService aveva accettato l'avvio e prima della scrittura del record di ritorno ordinario. In quest'ultimo caso il servizio e stato osservato in stato Running.

In tutti e tre i casi il recupero ha rimosso i servizi identificati senza nuovi avvii. Le repliche sono state conservate. Il percorso nominale v4, documentato nel commit d44fab72afe97a6fc211783386e9d29bc5be07ec, ha verificato le ricevute con l'autorita reale della sonda. Il primo tentativo nominale v5 ha superato il tempo del runner e non ha prodotto un riscontro nominale valido, anche se la rilettura successiva ha confermato che i servizi erano stati rimossi.

Le prove riguardano il recupero di servizi temporanei e ricevute di replica. Non sono state emesse firme di produzione o richieste di ammissione R4.
