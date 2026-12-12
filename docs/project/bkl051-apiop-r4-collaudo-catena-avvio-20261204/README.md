# BKL-051 · Collaudo della catena di avvio API-probe R4

Due esecuzioni su DSG-Shared hanno prodotto lo stesso riscontro. Il collaudo ha usato il modulo installato, il binding R4 e l'adattatore del padre con impronte fissate. I processi guardian e padre erano simulati e il registro canonico era escluso dalla fixture.

I cinque casi coprono un guardian non valido, un coordinatore occupato, un padre non valido, un errore nella costruzione del canale e un'identità FD3 errata. In ogni scenario il launcher ha conservato l'errore iniziale, osservato la chiusura degli attori simulati presenti e rifiutato il rilascio o un nuovo avvio. Il collaudo ha effettuato zero richieste al coordinatore e zero avvii di PixInsight.
