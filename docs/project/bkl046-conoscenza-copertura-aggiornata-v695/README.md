# BKL-046 · Copertura v1.146 e originali Drizzle v695

L'audit rilegge 708 originali dalla capsula storica e li confronta per Git blob con l'intero albero del commit 6604050bdfe0acf2b7b3742ac3b27dacd4a9d0d2. Prima del lotto risultano 225 originali presenti e 483 da consegnare. Sei dei 483 hanno già una copia portabile. Fra gli assenti, 230 hanno indicatori di revisione e 253 ne sono privi. Gli indicatori organizzano la revisione del contenuto.

Questo lotto consegna quattro rapporti Drizzle originali. La lettura integrale ha verificato che contengono descrizioni, limiti e misure dei test del progetto. I riferimenti ai dossier restano per nome e impronta. I relativi archivi e dati restano separati.

- 53 e 54 documentano la geometria di StarAlignment, la scrittura XDRZ da ImageIntegration e l'esecuzione numerica della pipeline. Il testo conserva il caso in cui l'impostazione di ImageIntegration ha prodotto fattori globali non unitari.
- 55 documenta il controllo a ingressi costanti e normalizzazione unitaria. I dodici casi supportano la regola di scala del drop per quel controllo e distinguono pixel scoperti da valori di intensità nulli.
- 60 conserva l'esito negativo rispetto alla soglia originaria e la sensibilità all'ordine di ingresso. Riordinare i dati per passare la soglia non è accettato come correzione scientifica.

Eseguire estrai.py con la capsula degli originali, l'inventario v590 e una directory vuota. Lo script verifica le impronte e scrive i byte originali. Il riscontro documenta i quattro blob del lotto e l'audit antecedente. Nessuna prova nativa nuova e nessuna chiusura scientifica BKL-046.
