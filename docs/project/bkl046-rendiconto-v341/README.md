# BKL-046 · Rendiconto v341

L'incremento integra quattro riscontri su DSG-Shared per il rilievo ARB sulla custodia R4.

- Se il padre ha già ricevuto start e il custode termina prima dell'ultimo controllo, il callback viene bloccato.
- L'avvio sospeso impedisce l'esecuzione del codice quando il custode è già uscito al ricontrollo. La perdita del custode fra ricontrollo e ripresa resta osservabile.
- Il coordinatore R18 R2 ha rifiutato 12 acquisizioni concorrenti o successive di BKL-046, BKL-049 e BKL-051. Il lock impedisce l'accesso finché lo conserva il padre. Dopo l'uscita del padre, il record attivo impedisce una nuova acquisizione.
- Il candidato con permesso per singolo tentativo blocca il lavoro dello script se perde il custode prima della pubblicazione o riceve un'identità difforme. Un permesso già pubblicato resta utilizzabile. Il testimone usa Node e le API PJSR sono simulate.

Il fascicolo per il riesame conserva la distinzione tra avvio del processo, inizio del lavoro dello script e ammissione di un'altra operazione. La semantica operativa del permesso e il comportamento nel runtime PJSR restano da verificare. L'osservazione corrente registra zero ricevute SCM, PixInsight chiuso e nessuna attestazione corrispondente alla policy comune R18 R2 sulla PR #659.

Il rendiconto conserva 4.920 requisiti, 14.521 criteri tracciati, 19 criteri finali del titolare aperti e tutti i 25 assi aperti nelle sette famiglie scientifiche. Le chiusure scientifiche restano zero. Il manifest consente di recuperare le sei fonti ai commit esatti. Il consolidatore controlla dimensione, SHA-256 e identificatore Git prima di generare i due JSON.

    python -I -S -B consolida.py . replica
