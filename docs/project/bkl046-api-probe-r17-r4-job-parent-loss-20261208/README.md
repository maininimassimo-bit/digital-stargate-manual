# BKL-046 · R17-01 · Perdita del padre con custode R4 vivo

Il custode R18 R2 in replica mantiene il lock, il Job Object e l'oggetto OriginalProcess del padre ottenuto mediante il protocollo BIND_ORIGINAL. Il banco estende tale oggetto con un'attesa sull'handle già autenticato, rileggendo PID e FILETIME prima e dopo il segnale di uscita. Al segnale il custode chiude l'unico handle residuo del job. In questo banco la chiusura è idempotente e non scrive record. Il processo custode resta vivo dopo la chiusura del job.

| Scenario | Testimone ripreso | Effetto osservato |
| --- | --- | --- |
| Uscita ordinaria del padre dopo l'effetto | Sì | Sì, prima dell'uscita del padre |
| Perdita del padre con testimone sospeso | No | No |
| Perdita del padre con testimone ripreso, apertura dopo la chiusura del job | Sì | No |
| Perdita del padre con testimone ripreso e chiusura deliberatamente ritardata | Sì | Sì, dopo l'uscita del padre |

Nell'ultimo caso il controller aspetta la conferma del segnale sull'handle del padre, apre la barriera del testimone e attende il suo effetto prima di consentire la chiusura. Questo dimostra che l'attesa seguita da CloseHandle agisce come cancellazione reattiva e lascia un intervallo osservabile. Un vincolo che vieti effetti immediatamente dopo la morte del padre richiede un meccanismo diverso o un contratto di autorità esplicito, verificato al livello dell'effetto.

In tutti e quattro i casi le tre richieste concorrenti BKL-046, BKL-049 e BKL-051 sono state respinte mentre il custode conservava il lock. Identità e byte dei tre record di replica sono stati riletti intatti. EOF senza RELEASE ha fatto terminare il custode senza ricevuta e il lock è diventato riapribile. Il banco non autorizza alcuna riconciliazione canonica.

Ripetere da archivio estratto con Python su DSG-Shared, verso un riscontro assente:

    python -I -S -B collauda.py replica.json O:\dsg-shared-runtime-v3

La generazione delle estensioni si riproduce con prepara-banco.py. Registro canonico, PixInsight e canale grafico sono fuori dalla prova.
