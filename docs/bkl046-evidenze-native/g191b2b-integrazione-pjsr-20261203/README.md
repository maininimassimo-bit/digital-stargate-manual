# BKL-046 · Integrazione della fixture G191B2B con il bridge numerico

Il backend deriva dallo storage CAL-9560 verificato per SHA-256. Mantiene i controlli su prenotazione corrente, identità delle directory, letture e scritture esclusive. La specializzazione vincola il manifest G191B2B, i dodici piani e i quattro confronti. Prima del sigillo verifica schema, tassi e scarti CALSPEC. Il marker di console richiede il sigillo verificato e la chiusura del bridge a codice zero.

Il collaudo usa il protocollo a righe e lo storage effettivi con API PJSR, processo bridge e stato della prenotazione emulati. La ripetizione del caso valido è respinta. Una prenotazione non corrente e un tasso alterato con SHA-256 ricalcolato vengono rifiutati prima del sigillo. Una ricevuta alterata o un'uscita bridge non riuscita lasciano il sigillo eventualmente già scritto senza marker terminale. Nessun rilascio R4 o avvio PixInsight è attestato.

Per riprodurre, usare collauda.cjs con lo staging dei moduli, una nuova directory di lavoro e la fixture estratta. Collocare manifest-scienza.json nella radice della fixture e i dodici piani in ingressi. I file valuta.js e adattatore.js provengono dalla fixture G191B2B. Per rigenerare storage.cjs passare a genera-storage.py lo storage CAL-9560 v783 e un nuovo output.

L'emittente dei ticket, il supervisore della finestra e il rilascio post-uscita restano da qualificare per G191B2B. [Fixture G191B2B](../g191b2b-fixture-pjsr-20261203/README.md)
