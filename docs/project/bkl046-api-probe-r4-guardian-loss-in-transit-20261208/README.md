# R18 R2 · Perdita del custode dopo la ricezione del comando start

Il collaudo si basa sul banco integrato che verifica la preparazione e la perdita del custode prima dell'invio. Su DSG-Shared, custode, storage e padre originale hanno operato come processi distinti, con il descrittore 0 selezionato dal banco del client BKL-051. Il wrapper di laboratorio ha atteso dopo la ricezione di start e prima di chiamare il controllo originale spawn_original_once. Il wrapper blocca la creazione di processi nel padre. Il callback sostitutivo, se raggiunto, scrive un indicatore ed emette un errore senza avviare programmi.

Il banco ha atteso il marcatore nel padre e poi ha arrestato il solo custode della replica. Il controllo originale ha rifiutato con R4_LAUNCH_CUSTODY_CUSTODIAN_EXITED e il callback non è stato raggiunto. Il secondo start e il rilascio sono stati respinti. Windows ha restituito 32 all'apertura concorrente del lock sia prima sia dopo la perdita del custode. L'apertura è riuscita una volta terminato il padre. I tre record della replica coincidono byte per byte e la ricevuta di rilascio è assente.

La prima prova ha raggiunto lo stato PREPARED e il banco ha esaurito la finestra di osservazione di 20 secondi prima di rilevare il marcatore. La prova conclusiva usa una finestra di osservazione più lunga. Nessun termine del launcher o criterio di ammissione è stato cambiato. Nel JSON, nativeStartSent descrive la fase di prepare. Il risultato del comando start in transito è in loss.

Il risultato riguarda un descrittore BKL-051 e il controllo che precede la chiamata nativa. L'intervallo successivo all'ultimo controllo della vita del custode resta distinto. La prova usa firme effimere, nessuna ammissione canonica e nessuna esecuzione PixInsight.

Riprodurre su DSG-Shared con gli ingressi della composizione R18 R2 già fissati. La destinazione temporanea del compositore deve essere libera. Il caso 0 ha richiesto circa quattro minuti nella prova conclusiva.

    node collauda.cjs 0
