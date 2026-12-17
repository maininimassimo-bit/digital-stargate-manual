# BKL-046 · R17-01 · Testimone con Job Object Windows

Il banco assegna al processo che detiene il lock R4 in replica l'unico handle di un Job Object senza nome, non ereditabile, con JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE. Il titolare usa CreateProcessW con STARTUPINFOEX, PROC_THREAD_ATTRIBUTE_JOB_LIST e CREATE_SUSPENDED. Controlla l'appartenenza del processo appena creato al job sul suo handle originale, poi riprende il thread solo se la prova lo richiede. Il controller osserva PID e FILETIME tramite un handle separato al processo, senza aprire un handle al job. [Attributo Job List](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-updateprocthreadattribute) · [Semantica dei Job Object](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects)

| Scenario | Ripetizioni | Marcatore scritto dal testimone |
| --- | ---: | --- |
| Titolare vivo e barriera aperta | 1 | Sì, uscita originale a zero |
| Titolare terminato prima della creazione | 1 | No, nessuna esecuzione osservata |
| Titolare terminato dopo la creazione, prima della ripresa | 1 | No, uscita osservata dall'handle originale |
| Titolare terminato dopo la ripresa, prima dell'apertura della barriera | 8 | No, uscita osservata dall'handle originale |

Il controller ha aperto la barriera subito dopo aver osservato l'uscita del titolare e prima di aspettare l'uscita del testimone. Le trenta richieste concorrenti BKL-046, BKL-049 e BKL-051 sono state respinte dal custode di replica dopo i dieci arresti. Le identità e i byte dei due record di acquisizione sono rimasti intatti e nessuna ricevuta di rilascio è stata creata.

La prova aggiunge una protezione per il processo già assegnato al job. Il banco non simula l'arresto durante CreateProcessW e non verifica effetti già avviati prima della perdita, eventuali processi ausiliari PixInsight, integrazione con gli handle Popen o chiusura grafica PJSR. Per un candidato operativo occorre legare l'unico handle del job alla stessa autorità R4 fino alla chiusura osservata e sottoporre a revisione i nuovi contratti di avvio e di errore. I file e il registro canonici restano fuori dalla prova.

Su DSG-Shared, ripetere da archivio estratto con Python e un percorso d'uscita assente:

    python -I -S -B collauda.py replica.json O:\dsg-shared-runtime-v3
