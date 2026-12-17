# BKL-046 — Sensibilità al campione al centro della Trifida

I due confronti ZTF del 2025 usano quattro notti distinte e due rivelatori. Sono stati ricalcolati i P90 pubblicati dai residui per stella, mantenendo i kernel e i fattori di normalizzazione fissati in addestramento. Due esecuzioni hanno prodotto lo stesso riscontro. [Piano congelato](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/020e31cd1aa7e749c36c685b269ddc663cf59fbb)

Nelle tre metà che restano sopra la soglia dopo l'omissione, tutti i 26 sottoinsiemi favoriscono la convoluzione per il P90 di forma e l'immagine senza convoluzione per quello di flusso a raggio 7. A raggio 3 il segno cambia in due di queste tre metà. La quarta metà scende a quattro stelle dopo ogni omissione e resta diagnostica.

Nella partizione con le stesse sette stelle in entrambe le coppie, tutte le 14 omissioni favoriscono la convoluzione per la forma. Il miglioramento a raggio 3 regge in 13 omissioni su 14 e il peggioramento a raggio 7 in 13 su 14. Le omissioni riusano le stesse stelle e non sono osservazioni indipendenti. La fotometria è relativa. Nessuna nuova esposizione, prova PixInsight o chiusura scientifica.

## Rettifica del campo v418

Il [riscontro v418](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/24ecd92aba0bc108d9e75f492c0e091528253004) usa il campo di controllo ZTF 2018 con centro distante 1,875° dal centro catalografico della Trifida, escluso dalle quattro immagini. La rettifica vale per le due voci del rendiconto che citano v418, per il titolo del riscontro e per la sua interpretazione. Misure e impronte storiche restano tracciabili.