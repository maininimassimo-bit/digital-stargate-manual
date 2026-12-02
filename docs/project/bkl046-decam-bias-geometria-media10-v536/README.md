# Verifica dei master bias DECam S12 con dieci grezzi per master

Per ciascuno dei tre master sono stati selezionati dieci ingressi già riconciliati nel catalogo a partire dalla lista HISTORY. La selezione distribuisce gli indici tra primo e ultimo ingresso disponibile, prima di leggere i pixel. Tutti i 30 estratti passano CHECKSUM e DATASUM per gli HDU primario e S12.

La media dei dieci grezzi dopo sottrazione dell'overscan supera tutti i criteri negli otto settori di ciascun master. Il ritaglio è di quattro pixel per lato, senza ribaltamenti, in 24 settori su 24. Le correlazioni vanno da 0,514 a 0,729. Il margine minimo sul secondo candidato è 0,372, con soglia 0,10. Le repliche sono identiche. Il precedente esito insufficiente su uno o due grezzi resta conservato in v535.

L'allineamento è verificato nei settori analizzati. L'uso di grezzi già elencati come ingressi del master non dimostra l'accuratezza del bias fuori campione. Il contributo additivo alle pose scientifiche e la prova nativa con PixInsight restano aperti.
