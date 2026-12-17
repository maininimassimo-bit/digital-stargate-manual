# Riferimenti e ricerca dei prodotti nativi delle serie 00 e 01

I manifest delle revisioni storiche identificano i 20 XISF di ingresso e le quattro mappe native. Tutti gli ingressi coincidono per SHA-256 e lunghezza. Sono conservati su K: quattro riferimenti binari Float64 little endian, ricalcolati dai momenti interi degli ingressi, per 23.777.280 valori. La rilettura di ciascun riferimento coincide con il rapporto.

La ricerca per impronta ha aperto 181 archivi esterni e 2.542 archivi annidati e ha letto 36 membri candidati. Nessuna delle quattro mappe native e nessuno dei due rapporti originali per pixel è stato localizzato nel perimetro esaminato. La ricerca ha avuto 140 errori o rifiuti di lettura. Il rapporto conserva l'impronta e la lunghezza esatte dei quattro XISF da ripristinare.

I riferimenti numerici sono pronti per un confronto futuro con le mappe native originali. Al momento il confronto diretto resta incompleto. La prova tecnica delle serie 02–09 resta distinta, con tutti i 95.109.120 valori riprodotti.

Usare riferimenti.py con la radice BKL051 e una nuova directory di uscita. Servono NumPy, gli XISF originali e i due manifest delle revisioni storiche su K:, oltre al verificatore BLU06 con l'impronta richiamata nel codice. cerca-complete.py richiede la radice BKL051, una cartella di uscita esistente ed eventuali ulteriori radici di archivi.
