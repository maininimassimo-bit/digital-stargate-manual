# BKL-046 · Ingressi delle quattro post-elaborazioni A826

Il grafo v2 documenta 32 ingressi SOF in ordine per ciascuna delle quattro pose. L'inventario verifica su storage H le dimensioni e le impronte delle sei calibrazioni statiche distinte. Per ciascuna posa controlla l'associazione delle 24 tabelle IFU al produttore della posa stessa, oltre all'associazione di SKY_LINES e SKY_CONTINUUM al singolo produttore del cielo.

Le due esecuzioni hanno prodotto lo stesso JSON, con SHA-256 1d3e5a75ddb2ad33289f9af151dcbf79a4707a2a74e5d3964bf52d148ca5626c. Cinque alterazioni del grafo sono state respinte senza produrre l'inventario. I casi rimuovono un IFU, duplicano un IFU, usano un IFU di un'altra posa, scambiano il nome del prodotto del cielo e alterano l'impronta di una calibrazione statica.

Le tabelle generate e il modello del cielo richiedono le rispettive ricevute dei lotti A826. Il controllo riguarda inventario e calibrazioni statiche. La ricetta muse_scipost non è stata eseguita durante questa verifica.