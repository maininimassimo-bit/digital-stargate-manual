# BKL-046 · Custodia della diagnostica Variable15 nello stream

Il terminale deposita la diagnostica completa usando i frame STAGE del bridge già archiviato. Lo storage verifica ordine, impronta, riempimento e dimensione, riassembla i byte e li rilegge sotto il legame della prenotazione prima di sigillare la diagnostica. Per accettare il payload numerico confronta tutti i campioni e le impronte dei parametri con la diagnostica riletta.

La prova positiva sigilla 72 casi simulati e produce un solo marcatore. I sette casi negativi non producono marcatori. Un calcolo interrotto conserva la diagnostica. Un blocco diagnostico alterato con digest di trasporto ricalcolato viene respinto al riassemblaggio. Un campione binario alterato con nuovo digest viene respinto per mancata corrispondenza con la diagnostica già sigillata.

Per riprodurre usare il collaudo del terminale con le versioni di storage.cjs, terminale.js e collauda.cjs di questo dossier e le altre dipendenze congelate del dossier precedente. API PJSR emulate, trasporto effettivo e file NTFS in registri isolati. Restano da integrare il launcher e il supervisore. Nulla è stato scritto sul registro canonico e PixInsight non è stato eseguito. [Terminale precedente](../variable15-pjsr-bridge-20261203/README.md)
