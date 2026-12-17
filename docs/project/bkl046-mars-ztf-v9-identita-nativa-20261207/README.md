# BKL-046 MARS/ZTF v9, identita dell'applicazione originale

Il padre ammesso pubblica PID, tempo di creazione e sessione dell'applicazione in un record associato alla prenotazione R4 e all'impronta dell'eseguibile. Il lettore verifica il file, i processi ancora vivi, il percorso dell'immagine e la parentela diretta tramite le API Windows. Il lettore conserva il riferimento iniziale e rifiuta modifiche successive. Il padre rilegge l'identita durante la verifica della finestra e la confronta con l'uscita osservata.

La replica Qt ha verificato la parentela reale. Ha rifiutato il padre diverso e la modifica del PID nel verbale. Dopo la modifica, la finestra testimone era ancora aperta e la prenotazione in replica era trattenuta. Il percorso ordinario ha chiuso la finestra e ottenuto la ricevuta R4 di replica. La trascrizione scientifica era sintetica.

Il manifesto congela i file della candidata. Restano la qualifica del dispaccio in Sessione 0 e le revisioni ARB/RQ. Nessuna ammissione canonica o chiusura scientifica.

API Windows consultate. [Identita del padre nel processo](https://learn.microsoft.com/en-us/windows/win32/api/tlhelp32/ns-tlhelp32-processentry32w) · [Snapshot del sistema](https://learn.microsoft.com/en-us/windows/desktop/api/tlhelp32/nf-tlhelp32-createtoolhelp32snapshot)
