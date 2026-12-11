# BKL-046 · Prima prova PJSR circoscritta alla pipe e all'ordine dei byte

Il componente prepara una prova con un solo prodotto di 12 byte. Dopo il controllo dell'ammissione e dell'identità del processo originale, avvia l'helper con i percorsi che l'host deve verificare. Controlla l'identità dell'helper, scrive le sentinelle dalla vista PJSR attraverso la pipe, rilegge i byte e attende l'uscita ordinaria del processo. Conserva il PID osservato prima dell'uscita. La ricevuta non autorizza il rilascio della prenotazione.

Il collaudo ha simulato le API PJSR e usato l'endpoint reale con file su O. Il caso valido ha scritto soltanto le sentinelle. Sei casi negativi hanno coperto autorità mancante, avvio o uscita fuori tempo, helper estraneo, byte difformi e uscita in errore. In tutti i casi il numero di chiamate DrizzleIntegration è rimasto zero.

Questa fase è separata dalla sequenza a otto bracci. Per l'avvio effettivo restano il trasporto autenticato del contesto verso l'helper, il collegamento al supervisore della finestra, la revisione indipendente con le impronte del fascicolo eseguibile e l'ammissione. Nessun avvio di PixInsight.
