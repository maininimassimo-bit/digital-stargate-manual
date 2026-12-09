# BKL-046 — catena storica verificata da GitHub, v389–v321

Il controllo estende il precedente intervallo verificato aggiungendo 31 coppie. La catena comprende 138 documenti e 68 collegamenti fra genitori e figli. Per i documenti si verificano SHA-256, dimensioni e identificatori dei blob Git. Le prime 57 coppie coincidono fra le due traversate con formati legacy.

Per il passaggio v352–v351 il campo storico revision individua il commit comune. Per le versioni con un addendum, il manifesto del commit individua i genitori e il controllo richiede che gli hash dei documenti coincidano con quelli dichiarati dal figlio. L'inferenza si arresta a v321 perché dal manifesto non è stato ricavato un percorso univoco di un rendiconto precedente con l'hash richiesto.

La verifica riguarda i file di conoscenza e i registri dei residui. Restano aperti le dipendenze storiche, gli originali residui e la baseline finale. Per riprodurre usare verifica.py con catena-v389-v352.json, un percorso di uscita nuovo e il limite inferiore 320.