# ZTF · Forma e flusso dei filamenti dopo aver isolato la risposta alla maschera

Sono stati riprodotti i tre campi del controllo con iniezione sulle sole notti donatrici. Il fit dell'incremento mediano a maschera fissata coincide con la differenza dei residui sulla notte valutata entro 1e-10 DN. La somma in apertura riproduce il flusso del rapporto di attribuzione. Per ogni caso si valuta il criterio congiunto del 5% sul flusso e del 5% sull'errore L2 del profilo campionato.

| Campo | Valutati / esclusi | Esiti congiunti entro soglia, maschera originale | Risposta apparente della maschera aggiornata | Solo segnale con maschera aggiornata | Sola forma normalizzata entro soglia, solo segnale |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cigno | 48 / 0 | 24 | 30 | 28 | 36 |
| M20 | 32 / 16 | 0 | 0 | 0 | 0 |
| Orione | 32 / 16 | 16 | 18 | 24 | 31 |

Il nuovo criterio congiunto conferma in questi casi le transizioni già riscontrate col flusso. Il rapporto distingue l'errore complessivo del profilo in apertura da quello di sola forma, a flusso normalizzato. Le 16 esclusioni in ciascuno dei due campi sono dovute a supporto insufficiente. La misura resta nell'apertura campionata e lascia aperto il trasferimento alla prova nativa.

Due esecuzioni hanno prodotto lo stesso JSON. Il pacchetto di archivio contiene la copia dei ritagli per Orione e M20 conforme alle impronte del manifesto originale. Per riprodurre, passare a forma.py la directory di quelle acquisizioni, il banco fondo-guadagno, il runtime scientifico, le iniezioni pixel, il banco delle maschere, il campo Cigno, il controllo sulle notti donatrici, il JSON di attribuzione e la directory di lavoro.
