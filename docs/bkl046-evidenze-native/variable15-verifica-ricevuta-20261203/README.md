# BKL-046 · Verifica numerica delle misure Square e Variable15

Il verificatore richiede 72 risultati distinti che riprendano le coordinate e le impronte del protocollo. Controlla copertura e campioni numerici separatamente. I 24 casi Square devono concordare su una sola combinazione di verso e origine, con tolleranza assoluta 0,000001 sul supporto comune. Per Variable15 registra il confronto diretto–LUT e controlla i campi piatti e la selettività dell’impulso blu. Conserva gli scarti diretti–LUT senza una soglia di equivalenza a posteriori.

Il collaudo passa con 72 risultati sintetici e rifiuta otto alterazioni, fra cui casi mancanti, duplicati o falliti, ingressi difformi, convenzioni incompatibili, campioni o coperture Square alterati e contaminazione da blu a rosso. Il collaudo usa le previsioni Square come dati simulati anche per Variable15. Non attesta misure effettive di quel kernel.

Il programma riceve previsioni.zip e un nuovo output. Senza --receipt esegue il collaudo. Con --receipt legge un oggetto BKL046_CFA_SAMPLED_OUTPUTS_V1 con coordinate, fixtureSha256, predictionPayloadSha256 e casi identificati da case e configuration. Ogni campione contiene peso e intensità, con intensità null a peso non superiore a 0,0000001. Il futuro produttore deve conservare anche la ricevuta originale del processo e il legame con la prenotazione R4. Questo programma si limita al confronto numerico e non attesta custodia, firma o ammissione. Nessuna prova PixInsight è stata eseguita.

[Previsioni Square](../variable15-fixture-riferimento-square-20261203/README.md)
