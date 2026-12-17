# BKL-046 · Client PJSR per la scrittura esclusiva Drizzle

Il client usa le proprietà e i metodi documentati nell'installazione PixInsight per ExternalProcess e ByteArray. Invia una richiesta alla volta, ricompone le risposte anche quando arrivano in frammenti separati e verifica sequenza, generazione dell'autorità e digest. Alla prima anomalia chiude lo standard input del processo helper senza ritentare.

Il collaudo simula l'interfaccia PJSR e usa l'endpoint di scrittura esclusiva di v178 con file reali su O. Il caso valido scrive le sentinelle, un piano da 16.384 byte e rilegge il piano. Nove casi alterano sequenza, generazione, digest, conferma di scrittura, stderr, temporizzazione o formato della risposta. Tutte le anomalie chiudono il canale.

Il client riceve un ExternalProcess già associato all'host. Restano da qualificare l'avvio e l'autenticazione del processo helper nel contesto effettivo di PixInsight, i metodi sulla build installata e l'autorità dal registro R4 attivo. Nessuna esecuzione PixInsight e nessuna ammissione.
