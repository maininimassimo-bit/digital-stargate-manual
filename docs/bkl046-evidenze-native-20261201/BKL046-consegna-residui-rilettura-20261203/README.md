# BKL-046 · Verifica di rilettura del pacchetto residuo

Il lettore verifica dimensione e SHA-256 dello ZIP, confronta l'inventario incorporato e rilegge ciascuno dei 34 originali verificando anche l'identificativo Git. In modalità GitHub controlla identità e visibilità privata del repository, abbina la release all'asset esatto, scarica i byte e rilegge i metadati al termine. La modalità GitHub effettua soltanto letture. [API GitHub degli asset di release](https://docs.github.com/en/rest/releases/assets)

Il collaudo ha usato il pacchetto reale e metadati remoti simulati. Ha respinto repository pubblico, asset errato, metadati cambiati durante la rilettura e una copia alterata senza variazione di dimensione. Il repository riservato candidato è privo di release al momento del controllo. La rilettura da GitHub dei 34 originali resta da eseguire dopo l'approvazione della destinazione e il trasferimento. La consegna integrale resta aperta.

`rileggi.py` accetta `--sources` e un nuovo `--output` prima della modalità `local` o `github`. La prima riceve il percorso dello ZIP. La seconda riceve nome e ID del repository, ID della release, ID dell'asset e directory di lavoro. Per riprodurre le prove, eseguire `collaudo.py` con `--sources` e un nuovo `--output`.
