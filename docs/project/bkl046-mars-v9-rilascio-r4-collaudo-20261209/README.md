# BKL‑046 · Collaudo del rilascio del controller MARS v9

Il replay usa i 59 membri della candidata corretta, il controller e il verificatore di rilascio effettivi, il guardiano Windows e un processo padre Python. Il guardiano usa un registro NTFS isolato. Il processo testimone riceve e ricontrolla il messaggio di dispatch, scrive evidenze sintetiche nel percorso assegnato alla prenotazione e termina.

Nel caso valido il controller osserva l'uscita a zero del padre, verifica i file di evidenza, invia `RELEASE` al guardiano e rilegge la ricevuta. Nei casi con fotogramma alterato o padre uscito con codice 23, la prenotazione della replica resta trattenuta e manca la ricevuta di rilascio.

Il permesso operatore e le evidenze di finestra sono simulati. Il replay non qualifica la firma operativa, il controllo grafico di PixInsight o l'ammissione in produzione. Nessuna azione è stata eseguita sul gate canonico.
