# BKL-051 F06 — prova di copia da O: allo storage fisico K

Su DSG-Shared, Node 24.22.3 coincide con l'eseguibile fissato dalla candidata F06, SHA-256 b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484. Il processo di prova ha creato un payload sintetico di 11.895.808 byte su O: e lo ha copiato in una sottocartella temporanea della condivisione dedicata DSG-K-BKL051-Permanent$. Le identità dei volumi sono distinte e le radici hanno conservato la loro identità durante il test.

Il controllo ha sincronizzato e chiuso le due scritture, quindi ha riaperto entrambi i file e confrontato tutti i byte tramite SHA-256. Una seconda apertura in modalità di creazione esclusiva è stata respinta con EEXIST e il digest del destinatario è rimasto identico. Le cartelle di prova sono state rimosse e i due rapporti coincidono con SHA-256 d6f1c2a70393cb2c859a25602d6e724e2e79370258a236f297c9a8b7fedbcfa8.

L'esito riguarda i permessi e la copia da un processo isolato con lo stesso eseguibile Node nella VM. La verifica dall'effettivo processo di acquisizione, l'integrazione nel launcher e la qualifica con i dati della camera restano aperte. Non sono state richieste ammissioni.
