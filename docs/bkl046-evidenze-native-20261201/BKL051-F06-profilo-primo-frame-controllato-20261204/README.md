# BKL-051 F06 · Analisi per riga del primo fotogramma

La misura rilegge dagli originali di ottobre il profilo fissato CAL-074 meno CAL-075. Dopo i controlli di telemetria, header e stream, legge le matrici XISF e calcola il primo fotogramma meno la mediana dei quattro successivi, nelle stesse coordinate del sensore. Riporta proiezione e correlazione con il profilo per riga, varianza a 64×64 e due differenze disgiunte fra le pose successive.

Ogni sessione mantiene separati i contrasti appaiati per durata con pausa e cambio di esposizione, più il contrasto di riconnessione con il suo scarto di pausa osservato. Non presume che due pause registrate nella stessa banda siano uguali. Nessun fotogramma viene escluso o corretto.

Il collaudo ha riletto il profilo storico e ha recuperato gli effetti inseriti nei 40 blocchi sintetici con errore assoluto minore di 0,02 in unità del profilo storico. Due esecuzioni hanno prodotto lo stesso rapporto. Il risultato del banco non quantifica l’effetto reale sulla camera. Restano necessari i dati originali controllati e i riscontri di provenienza del sensore e della telemetria.

Per l’analisi usare misura.py con la cartella runtime con NumPy, il rapporto del disegno, il piano, il registro JSON, gli originali e una destinazione nuova per il rapporto. Non avvia PixInsight.