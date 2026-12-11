# BKL-046 | File di conoscenza e rendiconto v371

La v371 riconcilia 39 file aggiunti dai sette commit successivi alla v370 e verifica i due documenti del rendiconto precedente. Le fonti corrispondono alle sette coppie di archivi su H: e K:.

- **Protezione VPHAS+ del fondo M20.** La prima coppia complementare ha aggiunto zero celle. Una seconda coppia è stata verificata sulle immagini native e ha aggiunto nove celle alle 115 originali, raggiungendo il minimo di 124. Le maschere ricavate dal riferimento rispettano insieme le soglie di previsione e di flusso in 16/72 configurazioni. Tutte riguardano il segnale spostato. Nessun caso centrale conserva il 90% richiesto.
- **Modello differenziale.** Il fit congiunto del fondo relativo ha ridotto il P90 in 24/24 confronti rispetto alle differenze non corrette e in 15/24 rispetto ai piani separati. Conserva il segnale simulato comune. La migliore variante robusta riduce il trasferimento massimo per il segnale di una sola visita da 7,00% a 3,60%, ma conserva al minimo l’89,81% nella visita originale. Resta sotto la soglia del 90%.
- **Accettazione.** Restano aperti il comportamento su osservazioni indipendenti, il fondo assoluto e il guadagno del rivelatore, oltre alla prova nativa con ammissione. Il rendiconto conserva 4.920 requisiti, 14.521 criteri, 25 assi aperti in sette famiglie e 19 criteri finali aperti. Nessuna nuova esecuzione nativa o chiusura scientifica.

Per riprodurre, estrarre l’archivio e passare a `consolida.py` la radice del pacchetto e una directory di uscita assente. Due esecuzioni hanno prodotto gli stessi byte. Per ricostruire le fonti pubblicate, `fonti-github.py` riceve una nuova cartella di destinazione e le radici di custodia H e K.
