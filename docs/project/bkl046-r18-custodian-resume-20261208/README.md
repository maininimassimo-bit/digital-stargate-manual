# BKL-046, ripresa del testimone sospeso da parte del custode R18

Nel banco il padre originale crea il testimone sospeso con l'handle del lock in una lista esplicita. Trasferisce al custode l'handle del thread primario con i soli diritti di interrogazione limitata e ripresa. DuplicateHandle chiude contestualmente l'handle del padre e GetHandleInformation restituisce Win32 6 su quel valore prima di altre allocazioni. Il custode controlla PID, tempo di creazione, associazione del thread al processo, identificativo del thread, lock e prenotazione. Il controller verifica l'identità di processo e l'appartenenza del testimone al job di replica.

| Caso | Riscontro |
| --- | --- |
| Nominale | Il custode invoca ResumeThread una volta. Il testimone conferma l'handle ereditato. Un secondo invio della richiesta viene respinto. |
| Custode esce dopo il trasferimento | Il testimone resta sospeso. |
| Custode esce dopo avere verificato la richiesta e prima della chiamata | Il testimone resta sospeso. |
| Identificativo del thread difforme | Il custode respinge il trasferimento per la ripresa. |

In tutti i casi il lock resta esclusivo dopo l'uscita di padre e custode finché il testimone è vivo. Il job, posseduto dal controller, consente di terminare i testimoni lasciati sospesi. Dopo l'uscita si riapre lo stesso lock NTFS. I tre record di prenotazione conservano le impronte e non viene emessa una ricevuta di rilascio.

Il controllo prova la chiusura dell'handle originale nel padre e l'ordine del percorso autorizzato nel banco. Il thread potrebbe essere riaperto da un processo con diritti sufficienti e il banco non dimostra il comportamento se il custode termina durante la chiamata di sistema. Restano da qualificare il canale operativo, il possessore del job, la gestione dei discendenti e il launcher effettivo. Non sono stati modificati il launcher installato o il registro canonico. Nessuna ammissione e nessun avvio PixInsight.

Riprodurre con Python del firmatario, opzioni -I -S -B e collauda.py su DSG-Shared. Lo script verifica le impronte dei tre banchi sorgente e della candidata Lease. Due esecuzioni hanno prodotto lo stesso riscontro.

[Trasferimento dell'handle](https://learn.microsoft.com/en-us/windows/win32/api/handleapi/nf-handleapi-duplicatehandle) · [Associazione del thread al processo](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-getprocessidofthread) · [Ripresa del thread](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-resumethread)

ARB e RQ hanno riprodotto i quattro casi da copie indipendenti in DSG-Shared. I verbali fissano le impronte del banco e del rapporto. RQ fissa anche quella del verbale ARB. Il rifiuto della ripetizione riguarda il dialogo di prova. Restano aperte la protezione del canale operativo, la persistenza del consumo e la caduta del custode durante o subito dopo ResumeThread.
