# BKL-046 — Collegamento fra grezzi, InstCal e master S12 di M83

Le tre coppie RAW–InstCal coincidono per numero esposizione, OBSID, data, filtro, durata e identificativo fisico S12. Il confronto dei pixel nelle due fasce fissate individua per ogni coppia uno spostamento InstCal di (1,1) rispetto all'area attiva grezza, senza ribaltamenti, con correlazioni da 0,904 a 0,955. Il risultato concorda con LTV (-1,-1).

La composizione con il master di v310, collocato a (4,4) rispetto all'area attiva, corrisponde a un offset master–InstCal di (3,3) su indici a base zero. Il test copre le tre pose storiche M83 del CCD S12 ed è limitato alla geometria testata. La corrispondenza non dimostra l'accuratezza del guadagno residuo. Nessun flat è stato riapplicato.

I tre estratti grezzi hanno DATASUM valido negli HDU memorizzati e CHECKSUM combinato difforme. Gli estratti sono conservati con SHA-256 e identificatore dell'archivio. Il rapporto è stato replicato byte per byte.
