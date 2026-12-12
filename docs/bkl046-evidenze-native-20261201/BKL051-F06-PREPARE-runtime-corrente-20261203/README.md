# BKL-051 F06 · PREPARE firmato e capacità di O:

La replica usa Python e Node fissati nel congelamento aggiornato, 125 moduli, un registro isolato, processi testimone reali e quattro chiavi Ed25519 effimere. La sola sostituzione nel punto d'ingresso indirizza l'osservatore al registro di prova. Il comando PREPARE con grant firmato per un altro piano è stato respinto. Con il grant esatto, il driver è arrivato al controllo della capacità e ha restituito DARK_STAGING_FREE_SPACE. La directory di output è rimasta vuota e EXIT ha concluso la preparazione senza avvio.

La funzione di stima originale, eseguita sul piano a cinque frame e sugli stessi input verificati per SHA-256, ha dato 3.376.300.032 byte richiesti. O: ne aveva 1.033.310.208. Il deficit misurato era 2.342.989.824 byte. Il limite è quello della preparazione e lascia fuori scratch e log nativi senza limite.

Con più spazio, il test verifica esplicitamente STAGED_NO_START_GRANT, cinque handle sugli ingressi e rilascio dopo EXIT. La replica registrata si è fermata correttamente alla verifica dello spazio e non attesta quel ramo positivo. Il file active.json canonico ha mantenuto la stessa impronta. Nessuna ammissione o nuova istanza PixInsight.
