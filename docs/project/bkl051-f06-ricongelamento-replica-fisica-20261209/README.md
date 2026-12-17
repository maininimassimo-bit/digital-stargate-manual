# BKL-051 F06, ricongelamento verificato su disco

Il generatore precedente serializzava LAUNCHER_POLICY_HEX con la rappresentazione Python di una stringa. Il parser effettivo in Node richiede gli apici doppi e ha respinto la replica con F06_DEPLOYMENT_POLICY_MISSING. Il generatore corretto usa una stringa JSON per quella dichiarazione e conserva il controllo negativo con apici singoli. I file e le configurazioni installati non sono stati modificati.

La replica su C: ha riletto 125 moduli Python e 23 componenti Node. Entrambi i loader hanno ricavato la stessa impronta del soggetto F06. Node ha verificato in sola lettura l'identità della directory del ledger e ha respinto il soggetto precedente e il trust segnaposto rispetto alla replica. La nuova impronta F06 è collegata al soggetto comune di prova.

Il riproduttore prepara.py richiede candidata F06, dossier comune, ricongela.py, documento trust di laboratorio e percorso replica-offline su C:. verifica.cjs riceve la replica, il trust di laboratorio, l'impronta F06 risultante, il trust segnaposto e il percorso del ledger. La verifica Python usa lo script verifica-soggetto.py del dossier Padre-Custodia-Fisica. Le chiavi scritte nella fixture sono esclusivamente pubbliche.

Il risultato qualifica il formato del ricongelamento sulla replica, senza firme di produzione o installazione. La qualificazione operativa richiede ancora il trust attestato, la ricostruzione nei percorsi finali, le revisioni e l'ammissione R4.
