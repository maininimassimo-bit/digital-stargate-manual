# BKL-046 · Callback del produttore DECam

L’adattatore collega i callback SPFC e MGC alla rilettura dei file e alla composizione delle ricevute. Controlla il percorso e l’impronta dell’ingresso, verifica che i nomi di uscita siano quelli dello stadio, conserva i byte della console e assegna ordinali crescenti a entrambe le fasi. La verifica indipendente prima di MGC è affidata al padre tramite la pipe.

Due repliche su NTFS hanno collegato le osservazioni sintetiche Orion e M20 ai record di uscita. Hanno verificato il rifiuto di un percorso FITS differente, della pubblicazione ripetuta, della console priva di esclusività e della perdita di ammissione simulata. I record non attribuiscono una causa a M20 senza una regola approvata.

L’adattatore richiede al launcher i controlli reali di ammissione ed esclusività e i riferimenti del piano. Le API scientifiche erano simulate. Nessun avvio PixInsight o ammissione canonica.
