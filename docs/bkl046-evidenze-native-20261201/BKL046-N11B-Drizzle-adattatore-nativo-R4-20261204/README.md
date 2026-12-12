# Adattatore delle evidenze native N11B per R4

L’adattatore riceve dal launcher un frame R4 già autenticato, i record originali, il manifesto del piano e il riscontro dell’handle del processo PixInsight. Controlla l’operazione N11B, il manifesto del coordinatore, l’identità del processo, la build 1719, la sessione, la cronologia e le impronte delle catture. Il risultato numerico richiede che la fase sia identificabile e che i controlli DQ concordino sulle coordinate del rivelatore.

Dopo la chiusura confronta il contesto custodito prima della chiusura con lo stesso handle, l’uscita a zero e i byte della ricevuta. Rilegge il valutatore e i record R4. L’adattatore è privo di operazioni di avvio, chiusura e rilascio. Il launcher dovrà fornire l’identità del processo attraverso il canale qualificato esistente e svolgere separatamente il controllo della finestra, la custodia degli artefatti e le verifiche di rilascio.

Due collaudi offline hanno prodotto rapporti identici. Il caso conforme usa una cattura sintetica presentata secondo il formato atteso dal launcher. I 14 rifiuti comprendono la prenotazione MARS v12 trattenuta, una ricevuta con formato di replica, impronte o sessione difformi, un altro processo all’uscita e una ricevuta alterata dopo l’uscita. Su DSG-Shared sono state verificate le impronte di PixInsight e del manifesto R4 installati. Nessun launcher nativo è stato eseguito.

Per il collaudo eseguire adattatore.py con il percorso del runtime NumPy e un nuovo percorso per il rapporto JSON.