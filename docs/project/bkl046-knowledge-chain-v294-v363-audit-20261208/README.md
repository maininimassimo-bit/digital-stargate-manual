# BKL-046 · Audit della catena di conoscenza v294–v363

L'audit fissa l'albero GitHub e le coppie conoscenza/rendiconto da v294 a v363. Verifica i 140 blob, le impronte SHA-256, 70 collegamenti alla conoscenza precedente, 70 al rendiconto precedente e 70 legami tra conoscenza e rendiconto della stessa versione. Il predecessore v293 è recuperato separatamente da H: e K: e vincolato dalle impronte pubblicate in v294.

Per ciascuno dei due volumi l'audit legge 71 ZIP e confronta i documenti estratti con i blob pubblicati. I tre ZIP di H: che risiedono nelle rispettive sottocartelle v340, v341 e v345 sono inclusi. Il manifesto remoto conserva il percorso effettivamente pubblicato anche quando cambia il nome della sottocartella.

L'intervallo preserva 4.920 requisiti, 14.521 criteri, 25 assi aperti in sette famiglie e 19 criteri Owner aperti. Il confronto riguarda la catena delle versioni e i due documenti per versione. Restano da verificare il trasferimento integrale degli allegati e delle prove, gli intervalli precedenti e la validazione scientifica.

Per riprodurre usare verifica.py con le radici degli archivi H: e K: e un nuovo output. Il contratto remoto è in fonti.json. La cartella fonti inclusa negli ZIP di audit contiene le letture di GitHub, e archivi.json indica le copie fisiche. Due esecuzioni hanno prodotto byte identici. [Versione finale dell'intervallo](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/8339de4198b9a39ad8e21ef717e1f9ec34004794/docs/project/bkl046-rendiconto-v363)
