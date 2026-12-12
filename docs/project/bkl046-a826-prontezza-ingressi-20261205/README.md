# A826 · Riscontro degli ingressi delle quattro pose

Le 96 tabelle scibasic, 24 per posa, sono presenti in archivio. Per ciascuna la verifica lega il canale e la posa al rapporto di selezione e riscontra la dimensione del file e l'impronta registrata nella ricevuta di archiviazione. Le quattro selezioni sono verificate per SHA-256 rispetto alla ricevuta della base scibasic. Due controlli hanno prodotto byte identici.

Il riscontro controlla l'associazione dei file e i metadati di archivio. Le impronte registrate non sono state ricalcolate sui FITS in questo passaggio. Per l'avvio di scipost resta necessario il prodotto verificato del calcolo del cielo, con convergenza registrata per tutti i 24 IFU. Il controllo non avvia elaborazioni.
