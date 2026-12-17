# BKL-046 · Pubblicazione della ricevuta dal PJSR

Il codice PJSR pubblica la ricevuta dopo la rilettura delle sentinelle e l'uscita dell'helper. Rilegge il file, verifica il digest e scrive una riga di console vincolata a prenotazione, descrittore e binding. Il lettore Python richiede una sola riga esatta dalla trascrizione associata al processo originale e verifica il digest su disco con due controlli dell'autorità.

Due esecuzioni con API PJSR simulate hanno prodotto la stessa ricevuta e lo stesso rapporto. I 14 scenari includono collisione del file e rilettura difforme, senza emissione della riga di console. Il lettore Python ha rifiutato duplicato, prenotazione estranea, digest discordante e perdita di autorità.

Restano l'integrazione con la trascrizione originale del launcher candidato, la revisione indipendente e l'ammissione. Il verbale prova il codice del produttore eseguito con API simulate. Nessun avvio PixInsight.
