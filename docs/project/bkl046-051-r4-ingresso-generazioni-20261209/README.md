# Selettore dei registri nell'ingresso R4

L'ingresso comune e quello protetto F06 del candidato richiedono la policy di passaggio nello stesso valore di registro Windows. La policy lega il selettore al suo hash e alla sua identità NTFS, i due file di blocco alle rispettive directory e `CURRENT.json` alla nuova generazione. Entrambi gli ingressi mantengono aperti il selettore e il blocco precedente durante la prenotazione. Il candidato verifica che il blocco precedente sia in sola lettura e che il suo registro non contenga una prenotazione pendente. Il nuovo gestore e il client di lettura usano `state-v2`.

Su DSG-Shared, ogni ingresso ha accettato il blocco corretto e respinto sette casi difformi, inclusi un selettore sostituito con gli stessi byte, un `CURRENT.json` alterato, il vecchio blocco ancora scrivibile e una prenotazione precedente trattenuta. Il collaudo usa gli handle NTFS e il codice dei due ingressi. Sostituisce in memoria la posizione e la lettura del valore di registro con una replica locale.

Il pacchetto è candidato alla revisione. Restano da qualificare la creazione e la custodia degli oggetti con le identità effettive, il mandato di pubblicazione e gli aggiornamenti di impronte nei descrittori a valle. I test non hanno usato il registro di produzione, richiesto ammissioni native o avviato PixInsight.
