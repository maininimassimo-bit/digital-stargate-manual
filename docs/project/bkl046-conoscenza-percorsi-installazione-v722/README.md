# BKL-046 · Originali con riferimenti all'installazione v722

Quattordici rapporti riportano uno o più nomi sotto la directory standard di installazione PixInsight. Questi nomi identificano documenti, script o risorse esaminati. Il rapporto 5 registra soltanto nomi e impronte delle formule e delle tavole esaminate. Due protocolli astrometrici sono risultati privi di percorsi nei valori JSON decodificati. Le segnalazioni precedenti derivavano dalla scansione del testo serializzato. [Impronte](impronte.json)

Il lotto conserva 16 rapporti con i byte originali verificati contro capsula e inventario v590. Include elementi di registrazione, ricampionamento, rumore astrometrico, metadati e costruttori LocalNormalization e SPCC. Sono preservati i limiti relativi allo sviluppo, alle dipendenze controllate e all'assenza di verifica fisica.

L'estrattore verifica separatamente l'impronta e i valori testuali decodificati. Accetta i soli riferimenti standard di installazione nei rapporti già esaminati. Nei due protocolli richiede assenza di percorsi. Sette prove di controllo hanno verificato l'accettazione prevista e il rifiuto di profili locali, percorsi esterni, riferimenti di rete e attraversamenti di directory. I riferimenti a profili locali rilevati in altri rapporti restano in custodia.

Per riprodurre le copie eseguire estrai.py con la capsula, l'inventario e una directory vuota. Nessuna prova nativa nuova e nessuna chiusura scientifica. [Lotto v721](../bkl046-conoscenza-gaia-narrowband-v721/README.md)