# BKL-046 · Endpoint a perimetro fisso per la verifica delle sentinelle

L'endpoint riceve il contesto come primo frame della pipe. Controlla il digest del file di consegna, la parentela Windows e l'autorità R4, quindi registra il consumo esclusivo del contesto. Risponde con la stessa generazione che il client vedrà all'apertura del trasporto. Ammette poi soltanto apertura, scrittura e rilettura di layout.f32le, in quest'ordine. Il canale attende la fine dello stream dopo la rilettura.

Il collaudo usa processi Windows distinti e pipe reali. Il caso valido ha scritto e riletto 12 byte. Un'apertura senza consegna, la richiesta di un piano d'integrazione e la fine anticipata della pipe sono state respinte. R4 ha trattenuto le tre prenotazioni di prova fallite. Le prove usano lo stesso delimitatore LF previsto dal client PJSR.

Il canale è ancora alimentato dal padre di prova. Resta da integrare il primo frame con il client PJSR e qualificare il collegamento all'host originale prima della revisione e dell'ammissione. PixInsight è rimasto chiuso e il registro canonico non è stato consultato.
