# BKL-046 MARS ZTF v9 — host PJSR

L'host usa le primitive PJSR File, FileInfo, ByteArray e CryptographicHash. Le letture XSPD sono limitate ai tre percorsi del tentativo e a 1 MiB per file. Per il trasporto ammette soltanto la famiglia di named pipe BKL-046 locale e applica il limite di 2048 byte. L'assemblatore usa lo stesso adattatore per conferma iniziale, ammissione corrente e canali scientifici.

L'host vincola la preparazione al piano custodito e conserva l'identità delle prove Orion prima di consentire la continuazione M20. L'attestazione locale può essere emessa una volta, con le stesse prove Orion e la medesima impronta del messaggio di avvio M20. La verifica indipendente dei file e l'autorizzazione per M20 restano responsabilità del padre sul canale attribuito al processo originale.

Il collaudo ha usato una named pipe reale con un sostituto del File PJSR, verificando il PID dal kernel. Un secondo collaudo ha riprodotto CreateFileW, GetFullPathNameW, WriteFile e ReadFile con i parametri Win32 della sorgente PCL installata. La lettura separata dell'intestazione e del corpo ha funzionato senza FlushFileBuffers. Impronte delle fonti installate:

- src/pcl/File.cpp SHA-256 7c2163a5dc198408a91547ffece3b78733548510f7bd5846946afd18321c3120
- doc/pjsr/objects/File/File.html SHA-256 da5bcdc82707eb5c2b2239732c8d863c35347a500f689923ccdf15bcee571656

Il risultato è una candidata per la prova nativa. L'esecuzione delle primitive dentro PixInsight, l'avvio e la chiusura del processo originale e gli esiti scientifici restano da verificare dopo revisione del launcher e ammissione R4.
