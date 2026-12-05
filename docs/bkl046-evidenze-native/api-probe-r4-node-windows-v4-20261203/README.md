# BKL-046 · API-probe con macchina a stati, blocchi file e custode R4 in replica

La prova collega il protocollo originale del padre e la macchina a stati, verificati per SHA-256, al client Node, all'handle Windows del processo testimone, al blocco file reale e al custode R4. La continuazione di revisione passa sulla pipe originale con HMAC e una nuova chiave effimera per ogni processo. Il fornitore di prova risponde ai controlli scientifici e grafici senza aprire finestre. [Protocollo del padre](../api-probe-r4-node-windows-v3-20261203/README.md) · [Sessione e primitive](../api-probe-r4-sessione-file-20261203/README.md)

Con uscita zero del testimone, il padre conserva il blocco del file fino al rilascio, verifica i byte sorgente e termina a zero dopo il comando exit. Il client verifica quindi la ricevuta R4. Con uscita 37 la finalizzazione è respinta e il blocco risulta ancora attivo prima della terminazione del padre di prova. La prenotazione rimane trattenuta nella replica.

Due esecuzioni hanno prodotto lo stesso rapporto su nove casi. Gli esiti scientifici, la revisione grafica e le azioni UI restano forniti dalla fixture. Il retainer di prova termina con codice 73 dopo il rilievo negativo, quindi la misura di contesa si riferisce all'istante prima di questa terminazione. Il registro canonico è rimasto invariato. Nessuna ammissione canonica o esecuzione PixInsight.

Riproduzione come nella serie v3. Win32.py verifica anche il verificatore della sessione conservato su H:. Il codice del launcher e del coordinatore viene letto dalle installazioni fissate dalla prova.
