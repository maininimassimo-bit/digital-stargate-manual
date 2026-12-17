# BKL-046 · Variante congelata con confronti espliciti

Il piano riusa le 18 unità logiche sintetiche già pubblicate, le due presentazioni, i tre seed, gli stessi pesi e la stessa grammatica. L'istruzione di sistema e i valori rimangono identici. A ogni riga viene aggiunto il confronto deterministico con la sua soglia, inclusa la distinzione per un dato mancante. L'esecutore non consulta l'oracolo né trasmette il giudizio complessivo al modello.

L'analisi confronterà per unità, presentazione e seed accuratezza, falsi ACCEPT e discrepanze tra presentazioni. Questa è una prova appaiata sullo stesso campione sintetico. La modifica verifica l'effetto dell'annotazione e non introduce unità confermative fisiche. [Primo esperimento](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/6f259e127d5715f618b046d084688a50e8e17696)
