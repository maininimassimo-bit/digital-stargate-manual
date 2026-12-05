# BKL-046 — Custodia del processo originale v618

Il modulo prepara il comando per una nuova istanza PixInsight con sorgente verificata, avvio senza script di startup e senza controllo aggiornamenti. I flag sono quelli della documentazione CLI installata e del precedente launcher Stream34. La funzione di preparazione non crea processi.

Il proprietario collega il binario al medesimo handle già restituito da Popen, osserva l'uscita e distingue un timeout con processo ancora attivo. Tre processi Python reali su DSG-Shared hanno restituito 0, 37 e 259. Il test ha respinto un'impronta di eseguibile diversa e una sorgente PJSR difforme.

Resta il collegamento al padre R4 e al provider grafico per la prova ammessa. PixInsight è rimasto chiuso.
