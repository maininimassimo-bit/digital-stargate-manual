# BKL-046 · Sorgente PJSR, supervisore ed endpoint nella stessa prova isolata

Il generatore assembla il candidato per una prenotazione di prova. Il sorgente effettivo si esegue con API PJSR simulate e chiama il servizio Python su file reali. Il relay del test trasporta i messaggi sulle pipe Windows dell'helper. L'helper verifica R4, scrive e rilegge le sentinelle. Il sorgente candidato emette la ricevuta e la riga di console. Il supervisore rilegge entrambe, osserva l'uscita dell'helper, verifica la finestra testimone e chiude normalmente solo nel caso valido.

Due serie hanno prodotto lo stesso rapporto. Con attestazione alterata la scrittura dei 12 byte resta disponibile per la diagnosi, mentre cattura, chiusura e rilascio non avvengono. Nel caso valido, R4 rilascia dopo che il padre è uscito.

Il test usa API PJSR simulate, console del banco di prova e R4 con registro isolato. La fase nativa richiede un launcher con ingresso controllato, supervisione interattiva e revisione esatta prima dell'ammissione. Nessuna esecuzione PixInsight o validazione scientifica.
