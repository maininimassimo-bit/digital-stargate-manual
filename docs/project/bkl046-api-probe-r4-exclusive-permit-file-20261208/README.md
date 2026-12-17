# API-probe R4 · Custodia NTFS del file di permesso

Il prototipo conserva il file temporaneo su un handle Win32 esclusivo dalla creazione fino alla pubblicazione. Scrive e sincronizza i 32 byte, ricontrolla la directory e il prerequisito del chiamante, quindi rinomina il medesimo file senza sostituire una destinazione esistente. Su errore prima della rinomina rimuove il temporaneo tramite lo stesso handle. Il banco riusa l'adattatore NTFS fissato per SHA-256. [Microsoft Learn, FILE_RENAME_INFO](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_rename_info)

In tre casi un secondo processo ha ricevuto l'errore Windows 32 sia tentando di aprire il temporaneo in lettura sia tentando di rinominarlo. Nel caso valido il nome finale era presente dopo la rinomina e risultava ancora illeggibile finché il primo handle era aperto. Dopo la chiusura, l'identità NTFS e i byte coincidevano con quelli del file originale. In caso di collisione il file già presente è rimasto intatto. Se il secondo controllo del chiamante fallisce, il nome finale non viene creato. I tre temporanei del banco sono stati ripuliti.

La separazione fra visibilità del nome e leggibilità incide sul lettore candidato, che oggi tenta di leggere appena compare il nome. Occorre verificarne l'attesa limitata per il conflitto d'accesso, mantenendo il rifiuto dei byte difformi. Il banco verifica il meccanismo NTFS con un prerequisito simulato. Restano da qualificare gli ACL dei ruoli reali, il collegamento al padre originale e il comportamento nel runtime PJSR. Nessuna integrazione nel launcher installato o richiesta R4. [Permesso legato al processo originale](../bkl046-api-probe-r4-original-bound-effects-permit-20261208/README.md)

Ripetere su DSG-Shared con Python, directory di prova locale O: e rapporto di destinazione assente.

    python -I -S -B collauda.py O:\dsg-shared-runtime-v3 replica.json
