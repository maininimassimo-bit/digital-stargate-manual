# BKL-046 · Scelta del raccordo saturo limitando la variazione della somma diretta

La regola sceglie il raccordo piu largo che cambia il flusso di apertura della posa lunga entro un limite prefissato. Se nessun raccordo passa, conserva la somma diretta della carica. Nella scelta si usano i tassi misurati sulla posa lunga e sul composito; il flusso breve di riferimento serve solo per valutare l'errore. Il supporto e gia congelato e include la maschera del riferimento.

A NGC288, con limite del 2%, si applica un raccordo in 28 configurazioni su 52 e si mantiene la somma diretta nelle altre 24. L'errore mediano assoluto e 1,20%, rispetto a 1,16% della somma diretta e 2,44% del raccordo fisso da 3 pixel. Restano entro il 5% 50/52 configurazioni, come con la somma diretta. Il residuo mediano al bordo scende da 361,48 a 314,66 e-/s, rispetto a 304,74 e-/s del raccordo fisso. Per NGC104, quattro configurazioni riusano una sola sorgente: il limite del 2% da un errore mediano del 2,50%, contro 3,22% della somma diretta e 1,11% a larghezza fissa.

Sono conservati anche i limiti dell'1%, 3% e 5%, i rifiuti precedenti e gli esiti per sorgente e posa. I conteggi riusano le stesse guide. Nessun limite viene scelto per l'uso generale. Restano aperti supporto senza riferimento, profili estesi e prova PixInsight.

Riprodurre passandogli, nell'ordine, i due riscontri della ricomposizione reale NGC104 e NGC288. Il codice controlla gli SHA-256 e ricostruisce i residui di flusso prima di confrontare le strategie. Due esecuzioni hanno prodotto gli stessi byte.