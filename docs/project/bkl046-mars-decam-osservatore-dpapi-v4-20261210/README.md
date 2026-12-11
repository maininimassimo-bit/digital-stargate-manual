# BKL-046 MARS DECam — custodia DPAPI della firma interattiva

Il candidato collega l'osservazione locale al firmatario dell'osservatore. La chiave viene aperta nel contesto DPAPI CurrentUser soltanto per una sfida vincolata al riscontro locale ancora valido. La firma è vincolata all'impronta della sfida e la lettura locale viene ricontrollata dopo l'apertura DPAPI. Il codice rifiuta il riutilizzo della stessa sfida.

Il collaudo ha usato il modulo DPAPI installato su DSG-Shared e una chiave effimera. Ha verificato la firma e il rifiuto di una sfida scaduta, ripetuta o con dati incoerenti. Ha anche verificato il rifiuto quando i dati della finestra cambiano durante l'apertura della chiave. La custodia installata è rimasta chiusa in assenza dell'attestazione richiesta. Restano da qualificare la sorgente operativa del riscontro e il servizio in Sessione 0.
