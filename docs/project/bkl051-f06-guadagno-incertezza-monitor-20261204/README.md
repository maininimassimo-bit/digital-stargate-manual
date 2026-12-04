# BKL-051 F06 · Sensibilità del guadagno al rapporto di illuminazione

Il controllo usa gli estremi esatti dell’integrale del monitor per limitare il rapporto q di illuminazione fra i due flat. Per ogni q confronta la varianza della differenza F1 − q F2 con la varianza D1 − q D2 dei dark abbinati. Divide la varianza netta per la somma dei segnali netti pesati con 1 e q². La misura conserva tutti i pixel di una coppia integra e rifiuta i frame che raggiungono i limiti del convertitore.

La varianza netta e il segnale pesato sono polinomi quadratici in q. I rapporti dei coefficienti nella base di Bernstein, con denominatori positivi, danno limiti conservativi sul quoziente. Il calcolo usa momenti interi e aritmetica razionale fino al confronto con la soglia. Se l’intervallo di guadagno non è positivo o supera l’ampiezza relativa fissata, il controllo respinge la coppia.

Il banco riproduce due coppie sintetiche con guadagno impostato a 1,600 ADU/elettrone e illuminazione del primo flat superiore del 20%. Con il rapporto esatto ottiene 1,601 e 1,602 ADU/elettrone. L’esempio impone un disallineamento ampio per verificare la reazione del metodo. Forzando q = 1, il valore salirebbe a circa 44,9 ADU/elettrone. Allargando l’inviluppo del monitor, entrambe le coppie vengono respinte per sensibilità eccessiva. Il banco ha controllato 24.120 valutazioni della funzione e sei rifiuti. Due esecuzioni hanno prodotto lo stesso rapporto.

Questi estremi variano il rapporto di illuminazione a osservazioni fissate. L’incertezza del campionamento, la stabilità del profilo spaziale, gli errori sistematici e il fit fra livelli restano verifiche separate. Il controllo si applica dopo la verifica delle identità XISF e del piano di acquisizione. La camera, il monitor e le soglie operative restano da qualificare con dati originali. Nessuna prova PixInsight è stata eseguita.

Eseguire collauda.py con la cartella NumPy e un nuovo output JSON. La replica usa anche inviluppo.py fissato per SHA-256 nel dossier adiacente sul K fisico. [Incertezza di sincronizzazione](../bkl051-f06-illuminazione-inviluppo-20261204/README.md)
