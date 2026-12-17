# 30 Doradus A826 · Comparazione incrementale a quattro pose

Il confronto rilegge i rapporti IFU verificati tramite impronte SHA-256 per le stesse esposizioni. Prima dell'aggregazione richiede che, aggiungendo la quarta posa, il supporto comune per ogni banda sia un sottoinsieme del supporto a tre pose. Ricalcola quindi sei contrasti delle prime tre pose per isolare la selezione delle slice e il cambiamento dei pixel corrispondenti.

Il prefisso IFU 01–08 copre 381 slice centrali a tre pose e 380 a quattro pose. Due ripetizioni hanno prodotto gli stessi byte per l'aggregato e per la scomposizione. Su copie temporanee, il verificatore ha respinto una falsa dichiarazione di completezza, una mediana alterata, un rapporto IFU alterato e una slice duplicata con impronta ricalcolata.

Il rapporto è parziale. Per completarlo occorrono i rapporti di tutti i 24 IFU. Il modello fisico del cielo richiede l'esito della riduzione indipendente.
