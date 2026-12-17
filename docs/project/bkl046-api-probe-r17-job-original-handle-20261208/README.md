# BKL-046 · R17-01 · Handle originale e codice zero dopo cancellazione del job

Il banco esegue senza modifiche ApiProbeSession dal sorgente fissato. Usa un testimone Win32 creato sospeso con l'attributo JOB_LIST e un tipo distinto contenente gli handle propri di CreateProcessW. I corpi di cattura e osservazione Win32 sono quelli del supervisore storico, con adattamento del solo ingresso al tipo del testimone. I provider, il budget e i lock delle sorgenti della sessione sono simulati. Il banco verifica che il supervisore catturi l'handle prima di ResumeThread e che osservi PID, FILETIME ed uscita sempre dallo stesso handle. Il percorso dedicato rifiuta un oggetto Popen.

| Caso | Ripresa | Effetto | Codice osservato | Uscita ordinaria accettata |
| --- | --- | --- | ---: | --- |
| Ordinario | Sì | Sì | 0 | Sì |
| Uscita esplicitamente non zero | Sì | Sì | 17 | No |
| Chiusura del job prima della ripresa | No | No | 0 | No |
| Chiusura del job dopo la ripresa, alla barriera | Sì | No | 0 | No |

Nelle due cancellazioni il controllo precedente, adattato al solo tipo, ha accettato il codice zero dall'handle originale. Il nuovo controllo richiede una ripresa registrata e l'assenza di revoca. La cancellazione controllata registra la revoca prima di chiudere il job. Il codice zero dopo la cancellazione è un risultato empirico su DSG-Shared e non viene assunto portabile. Nessuno dei quattro casi ha consentito una seconda creazione del processo.

Resta da integrare la transizione di revoca con la custodia R4 reale, includere la prova di chiusura grafica e qualificare il comportamento durante una perdita del titolare fra le chiamate native. Il solo exit code non è sufficiente per autorizzare il rilascio o accettare un esito scientifico. Nessuna modifica al launcher installato o al registro canonico e nessun avvio PixInsight.

Ripetere da archivio estratto su DSG-Shared con Python e un percorso d'uscita nuovo:

    python -I -S -B collauda.py replica.json O:\dsg-shared-runtime-v3
