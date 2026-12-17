# API-probe R4 · Attesa del permesso durante la chiusura dell'handle

Il nome del permesso può essere già visibile mentre il publisher mantiene l'handle esclusivo. Il lettore ripete soltanto l'apertura in lettura, entro il termine monotono e assoluto già previsto. Dopo ogni apertura fallita chiude una volta lo stesso oggetto File. Un errore di chiusura interrompe l'attesa. Una volta aperto, il file viene letto e verificato una volta. Contenuto errato, annullamento o scadenza bloccano l'ingresso al probe.

Il banco esegue il publisher Win32 originale su una directory NTFS isolata e interpreta il candidato in Node con una replica delle API PJSR. In cinque casi la prima apertura ha incontrato un conflitto reale. Il caso valido ha proseguito una sola volta dopo la chiusura del publisher. Conflitto persistente, annullamento, errore di chiusura iniettato e contenuto alterato si sono fermati prima dell'ingresso al probe. I risultati degli otto casi del banco precedente sono rimasti identici byte per byte.

La documentazione locale PJSR 1.9.6 di File descrive openForReading come apertura condivisa in lettura su Windows e close come operazione senza effetto se il file non è aperto. Il collaudo usa una replica di questi comportamenti. Restano da qualificare il comportamento effettivo in PJSR e l'integrazione con il padre e la policy operativa. Nessuna ammissione canonica e nessun avvio PixInsight. [Custodia del file](../bkl046-api-probe-r4-exclusive-permit-file-20261208/README.md)

Ripetere su DSG-Shared con Python, Node, directory di prova locale O: e rapporto di destinazione assente.

    python -I -S -B collauda.py percorso-node.exe O:\dsg-shared-runtime-v3 replica.json
