# BKL-046 · Riferimento Square per la fixture CFA proiettiva

Il programma controlla l’archivio degli ingressi, rilegge i campioni Float32 e verifica la corrispondenza delle matrici XDRZ col protocollo. Calcola in aritmetica razionale le 4.800 partizioni d’area dei pixel di uscita per i 24 casi Square, su 100 coordinate interne. Incrocia matrice diretta o inversa e tre scostamenti di origine. Nel controllo traslato, una formula indipendente restituisce gli stessi pixel sorgente. Nello scenario a impulso blu, il supporto è identico al caso piatto e variano soltanto campioni blu.

Nel caso proiettivo, ogni coppia di ipotesi differisce in almeno un campione sul supporto comune. La minima separazione massima tra coppie è 0,00215–0,00362 per i quattro pattern, rispetto alla tolleranza pianificata di 0,000001. Le previsioni conservano separatamente area normalizzata e intensità. Una seconda generazione riproduce esattamente lo ZIP e il rapporto.

Questo riferimento permette di discriminare le convenzioni quando saranno disponibili le misure native. I valori sono condizionati all’operatore geometrico Square definito e non attestano ancora la convenzione usata dal processo né la risposta di Variable15. I bordi e la mappa dei pesi del processo devono essere verificati separatamente. Nessuna prova PixInsight è stata eseguita.

Per riprodurre usare verifica.py con fixture.zip, oracolo.py del controllo proiettivo storico e due destinazioni nuove per previsioni e rapporto. [Ingressi e protocollo](../variable15-fixture-proiettiva-20261203/README.md)
