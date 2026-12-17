# BKL-046 · NGC 6888 · replay AstroDrizzle per associazione

Il protocollo esegue quattro rami, uno per visita e tipo di prodotto.
Il preflight ha verificato i dieci ingressi scientifici e MDRIZTAB in
tutti i rami. Il runner verifica versioni, dimensioni e SHA-256, copia in
directory nuove e richiede il riscontro della riga 42 nel log. Confronta
le maschere per chip con gli originali, ricontrolla l'hash degli originali
e misura separatamente le differenze del bit 4096 e degli altri bit.
L'esecuzione usa le WCS attive nei prodotti distribuiti dall'archivio.

Il confronto è stato collaudato con coppie sintetiche delle stesse
dimensioni, comprendendo maschere identiche, cambiamenti a cavallo di
blocchi di righe, WCS traslata e digest errato. Due repliche hanno
prodotto SHA-256 identico
f7f1eb30423d79cf940c9153bea1659cd40d29b1cccc6a72685dc5a34e017177.
Il collaudo ha esercitato il confronto e i rifiuti. L'esecuzione nativa
dei quattro rami sulle esposizioni HST e la riconciliazione delle
eventuali differenze restano da verificare.
