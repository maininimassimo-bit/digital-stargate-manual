# BKL-046 · Legame del montaggio Orione al ticket R4

Il modulo riceve dal launcher i byte dei record R4 e il frame già autenticato, oltre allo snapshot dell'handle originale PixInsight e alla risoluzione dello stato di rilascio. Verifica il protocollo, la milestone, l'operazione, la cronologia e l'identità di processo e sessione. Rilegge il manifesto e i 20 asset di montaggio. Il ticket risultante lega l'impronta del manifesto e del piano alla prenotazione e all'handle. Le integrazioni scientifiche richiedono ancora la misura del testimone. [Montaggio verificato](../bkl046-orion-f658n-stage-candidata-r4-20261204/README.md)

Due repliche restituiscono lo stesso rapporto. I dieci casi respinti includono la prenotazione MARS tuttora trattenuta, rilascio già presente, record acquisito cambiato, frame errato, cambio di processo, sessione o FILETIME, montaggio alterato e richiesta di usare una replica come cattura nativa. Il caso con la prenotazione MARS usa i byte del registro canonico letti senza modificarlo. Il controllo finale rilegge gli stessi byte. [Rapporto](riscontro.json)

Il ticket di prova è rimasto in memoria. L'integrazione successiva deve ottenere il frame dall'ammissione autentica, riaprire i record custoditi e passare il ticket al processo originale prima di acquisire il testimone. Nessun ticket di produzione è stato emesso.
