# BKL-046 · Raccolta degli artefatti dal produttore PJSR

Il componente fissa nomi e limiti per ricevuta SPFC, console, XISF calibrato e modello. Conserva la console come byte e rilegge i file prima di registrare dimensione e SHA-256. I controlli di ammissione restano attivi durante la raccolta. A valle, il padre confronta i riferimenti con gli artefatti in custodia.

Due repliche su NTFS hanno verificato nove casi, inclusi Orion con modello, M20 senza modello, collisioni, perdita di ammissione, scrittura alterata e impronta inattesa. La console di prova conteneva BOM, CRLF, byte non ASCII e un byte nullo. La rilettura li ha mantenuti tutti.

La classe File PJSR era simulata tramite un adattatore Node per NTFS. Le semantiche di scrittura e spostamento della build installata e il collegamento ai callback scientifici restano da qualificare. Nessuna esecuzione PixInsight, ammissione R4 o chiusura scientifica.
