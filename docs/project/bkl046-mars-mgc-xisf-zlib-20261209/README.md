# BKL-046 MARS / MGC · Lettura offline di modelli XISF zlib

Il lettore verifica lo SHA-256 del file originale e, se presente, il checksum del blocco memorizzato prima della decompressione. Supporta blocchi allegati Float32 e Float64, zlib e zlib con byte shuffling, anche con sottoblocchi misti compressi e memorizzati. Verifica le lunghezze totali e individuali. Il vecchio verificatore rilegge una rappresentazione temporanea in memoria, conservando i byte originali come evidenza. Il lettore non trasforma orientamento, unità o scala. [Specifica XISF, §10.5–10.6](https://pixinsight.com/doc/docs/XISF-1.0-spec/XISF-1.0-spec.html)

Il collaudo usa il WCS del FITS DECam di Orione e pixel sintetici con segno e zero negativo. I sei casi nominali conservano tutti gli 8.376.324 campioni e le 1.089 coordinate WCS. I sette casi alterati sono respinti, inclusi checksum errato, troncamento, dati dopo il flusso, lunghezze incoerenti e impostazione di shuffling errata. Due esecuzioni danno lo stesso rapporto.

Questo lettore riguarda il perimetro Float32/64 a blocchi allegati del valutatore MGC. LZ4 e Zstandard restano fuori da questa estensione. Il collaudo non stabilisce quale codec userà la prova nativa, non conferma provenienza o scala di un futuro prodotto PixInsight e non modifica file o script installati. Il confronto MGC effettivo resta vincolato all'ammissione R4.
