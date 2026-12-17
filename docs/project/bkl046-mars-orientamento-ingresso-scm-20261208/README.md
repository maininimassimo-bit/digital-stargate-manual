# BKL-046 · Ingresso della richiesta per l'emittente MARS/ZTF

Il modulo ricostruisce la custodia R4 a partire dagli handle del padre, del coordinatore e dell'osservatore indipendente. Verifica gli hash dei tre record, la prenotazione, la directory, il soggetto e il mandato attesi. Il record di consumo del servizio si crea in esclusiva e si rilegge tramite un handle tenuto in sola lettura. Il riuso dello stesso nonce viene respinto anche in una nuova invocazione della funzione.

In replica con il sorgente esatto del coordinatore installato, la richiesta è stata legata ai record e all'osservatore originale. Il collaudo ha respinto un mandato diverso, un osservatore coincidente con il padre, un'identità temporale errata, un hash di record alterato e il riuso della richiesta. La sessione di prova usa firme temporanee. Il servizio Windows installato, il registro canonico, PixInsight e il vault di produzione sono rimasti fuori del collaudo.
