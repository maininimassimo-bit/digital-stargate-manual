# BKL-046 · Autorità R4 durante lo scambio dell'helper Drizzle

L'helper usa il canale Node/Python per interrogare l'autorità R4 prima di consumare la consegna, aprire il deposito, scrivere e rileggere. Il server verifica i record del registro isolato e i cinque ruoli Windows. Il supervisore conserva i propri handle e verifica l'uscita dell'helper prima dell'azione sulla finestra.

In due esecuzioni su DSG-Shared il caso valido ha prodotto i 12 byte attesi, la chiusura ordinaria della finestra e il rilascio dopo l'uscita del padre. Una modifica del record originale dopo l'apertura e prima del put ha lasciato il deposito vuoto. Un'attestazione alterata dopo la scrittura ha impedito cattura e chiusura. Le due prenotazioni avverse sono rimaste trattenute.

Il trasporto e i controlli si sono svolti su registro isolato. La ricevuta terminale proviene ancora dal banco di prova. Restano il produttore della ricevuta PJSR originale, il launcher per la revisione indipendente e l'ammissione. Nessuna esecuzione PixInsight o chiusura scientifica.
