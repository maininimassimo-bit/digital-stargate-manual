# BKL-046, recupero della ripresa R18 dopo l'arresto del custode

Il banco riusa la creazione sospesa, il trasferimento dell'handle del thread e il lock R18 in una replica NTFS. Il custode crea in esclusiva un record di consumo associato a prenotazione, PID, tempo di creazione, TID e identità del lock. Prima di chiamare ResumeThread scrive, svuota il buffer e invoca fsync. Se la chiamata restituisce 1, scrive separatamente una ricevuta con l'impronta del record di consumo. L'arresto è iniettato nel processo del custode ai confini indicati.

| Arresto osservato | Risposta originaria | Riscontro in un processo nuovo | Testimone visto dal controller |
| --- | --- | --- | --- |
| Nessuno | Ricevuta | Ritorno registrato | Eseguito |
| Dopo il consumo, prima di ResumeThread | Assente | Esito indeterminato | Rimasto sospeso |
| Dopo ResumeThread, prima della ricevuta | Assente | Esito indeterminato | Eseguito |
| Dopo aver scritto la ricevuta, prima della risposta | Assente | Ritorno registrato | Eseguito |

In ciascun caso il processo nuovo rilegge l'intento e rifiuta l'acquisizione esclusiva dello stesso slot sia per la richiesta originaria sia per una variante con TID difforme. Nessuna riscrittura del journal. La sola assenza della ricevuta lascia indeterminato l'esito di ResumeThread. Il controller osserva il processo originale, conserva il lock finché vive e verifica la riapertura dello stesso oggetto NTFS dopo l'uscita. I tre record di prenotazione rimangono intatti. Nessun rilascio ordinario.

Il giornale è nella replica. La prova inietta arresti del processo prima o dopo la chiamata di sistema. Restano aperti il guasto di alimentazione, l'interruzione durante ResumeThread e l'integrazione con il canale operativo. Per la produzione restano da qualificare la custodia del journal, l'identità dello slot, i casi di cancellazione o manomissione e il recupero del processo originale sotto il coordinatore.

Riprodurre su DSG-Shared con Python del firmatario, opzioni -I -S -B e collauda.py. Il banco verifica le impronte delle quattro prove sorgente e della candidata Lease. Nessun accesso al registro canonico, nessuna ammissione e nessun avvio PixInsight.

[Semantica di fsync in Python su Windows](https://docs.python.org/3/library/os.html#os.fsync) · [ResumeThread](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-resumethread)


ARB e RQ hanno riprodotto i quattro casi da copie indipendenti in DSG-Shared. I verbali fissano le impronte del banco e del rapporto. RQ fissa inoltre quella del verbale ARB. Le approvazioni hanno per oggetto il collaudo isolato.
