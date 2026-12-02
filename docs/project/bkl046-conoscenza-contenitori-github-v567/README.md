# BKL-046 — ricerca dei rapporti nei contenitori GitHub

Il controllo estende v566 dai singoli blob byte per byte ai documenti JSON riformattati e agli oggetti e array incorporati. Si usa una copia Git completa per i 606 riferimenti fissati. Tutti i 708 rapporti storici sono riletti dallo ZIP di conservazione con verifica di lunghezza e SHA-256. Il confronto strutturale ignora ordine delle chiavi e formattazione e usa i tipi numerici del parser Python. Esclude documenti con chiavi duplicate e non ricerca equivalenze semantiche di documenti trasformati.

Sono stati letti 19.642 blob raggiungibili, pari a 1.380.898.758 byte, e analizzati 6.309 documenti JSON diretti e 429 nei contenitori ZIP, gzip e tar riconoscibili. Non sono emerse corrispondenze con i 708 rapporti. Due esecuzioni hanno prodotto lo stesso riscontro.

Il primo frammento di un archivio IGAPS a quattro parti risultava illeggibile singolarmente. Le quattro parti sono state ricomposte a partire dal commit `ff90e464db013bfe8ab02ea8ffb09f25b746b071`. Il controllo verifica impronte di ogni parte, SHA-256 dell’intero ZIP e CRC dei 537 membri. Anche nei due documenti JSON di questo archivio non sono emerse corrispondenze. Il risultato è in `archivio-diviso.json`.

L’API GitHub elenca una release pubblicata e zero asset allegati. I riferimenti, i metadati dei blob e la copia Git di verifica sono conservati come evidenze. Restano fuori dal confronto documenti in formati non riconosciuti, contenuti codificati dentro stringhe, riferimenti non inclusi e versioni semanticamente trasformate. Il trasferimento completo e il perimetro di ridistribuzione restano aperti.

SHA-256 di `riscontro.json` `9508449ef414c59785d4993ae0994c8a5eaca2a085d7f7faa4f1a8ec193f0111`.
