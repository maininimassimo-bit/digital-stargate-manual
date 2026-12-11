# BKL-046 MARS/ZTF — esportazioni FilterManager per le quattro fasi SPFC

L'adattatore PJSR richiama FilterManager nel profilo isolato e usa quattro nomi distinti nella directory della prenotazione. Controlla la continuità dell'ammissione prima e dopo l'esportazione. Invia al supervisore lunghezza e SHA-256 con identità del tentativo, fase e invocazione. Accetta la risposta solo se riprende la stessa identità, lo stesso profilo semantico e il pin NTFS dei byte appena esportati.

Il caso nominale ha prodotto quattro file distinti. La replica ha respinto una collisione senza sovrascrivere il file, un'associazione errata, la perdita di ammissione dopo la scrittura, il replay, una QE alterata e una ricevuta estranea. Due esecuzioni hanno prodotto lo stesso riscontro.

Le scritture e riletture NTFS e il verificatore Python sono reali. FilterManager e le risposte di custodia sono simulati in questo banco. Restano da collegare il trasporto con la custodia già collaudata nel padre, verificare FilterManager nativo e qualificare il launcher sotto R4. Nessuna ammissione o esecuzione PixInsight.
