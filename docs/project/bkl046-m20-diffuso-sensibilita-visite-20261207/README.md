# BKL-046 · Sensibilità del confronto diffuso M20 alla rimozione di visite ZTF

Il controllo riproduce il risultato nominale a 4″ sulle 18 visite. Si ripercorrono la selezione a due osservazioni per campione e il minimo di 20 campioni per cella quando si esclude una visita o una coppia. La popolazione di riferimento è limitata al supporto già qualificato. Il confronto fotometrico si ripete solo per le esclusioni singole che conservano almeno 250 pixel SHASSA. In ogni confronto completo ed escluso si usano gli stessi campioni e si ristimano gli offset sui quadranti di stima.

Il riferimento contiene 15.198 campioni, 682 celle e 252 pixel SHASSA. Quindici esclusioni singole su 18 conservano almeno 250 pixel. Le tre rimanenti restituiscono 248, 248 e 244 pixel. Cento esclusioni di due visite su 153 superano o eguagliano la soglia. Con una visita per campione in ciascun anno si ottengono 247 pixel. I due anni separati ne hanno 224 e 240.

Nei 15 confronti sul supporto comune, dopo gli offset additivi e il modello piano+r+i, omettere una visita cambia la correlazione di rango NB659–ZTF r al massimo di 0,00304 in valore assoluto. La correlazione resta negativa. ZTF r–SHASSA resta positiva, con variazione massima 0,00235. La stabilità condizionata al supporto non qualifica una replica tra epoche e non decide la calibrazione del diffuso.

Riproduzione su DSG-Shared con `verifica.py <radice-fonti> <scratch> <FITS-VPHAS> <radice-FITS-H> <rapporto>`. Le due esecuzioni hanno prodotto SHA-256 1e99dc365bc2a8b08aca3f25900dd58abdb7222a6ac8d786dcaab83e00933ace. Nessuna prova PixInsight.