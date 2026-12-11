# R4 · Ripresa con custodia Windows continua

Il processo Python mantiene aperto lo stesso handle esclusivo mentre Node verifica il catalogo firmato, controlla il prefisso e pubblica ogni fase della replica. Le osservazioni usano l'handle detenuto dal processo Python. Il valore di registro di prova è scritto come `REG_SZ` e sincronizzato in una chiave isolata sotto `HKCU`.

Il collaudo ha completato tutte le 23 fasi mantenendo la custodia. Ha verificato 45 aperture concorrenti respinte con codice Windows 32 e una sola scrittura del valore di registro. Ha respinto la revoca dell'autorizzazione di prova prima della prima sostituzione. Al termine ha riletto i 17 membri firmati, rilasciato l'handle e verificato la rimozione della chiave temporanea.

L'autorità del collaudo deriva dalle firme effimere del banco di prova e vale solo per la replica. Per la produzione occorrono il mandato effettivo, i controlli sull'identità dell'archivio e sul namespace di destinazione e la qualifica dell'adattatore elevato per `HKLM`. Questo pacchetto non apre il gate e non richiama PixInsight.
