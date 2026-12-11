# BKL-046 · Custodia di processi Node reali per ARB-APIOP-R4-001

La prova rilegge il modulo corretto installato e i due descrittori storici, tutti vincolati per SHA-256. La regressione precedente sui sei casi simulati riproduce lo stesso testo JSON dopo uniformazione delle terminazioni di riga.

La nuova prova passa alla classe di custodia gli oggetti ChildProcess restituiti da Node su DSG-Shared. Per ciascun ruolo, custode e padre, un eseguibile volutamente assente produce la sequenza di controllo con PID mancante, errore asincrono ENOENT e chiusura. La classe conserva l'oggetto originale e il primo errore, osserva l'evento asincrono e blocca la custodia.

Un secondo controllo usa un processo Node di prova senza interfaccia, chiuso ordinariamente tramite fine dello stdin. La classe verifica l'handle, respinge la cattura duplicata e osserva codice zero per entrambi i ruoli. L'uscita anticipata del custode è trattata come perdita di custodia. Il banco passa i processi direttamente alla classe e mantiene disabilitati i canali di produzione. Il risultato copre il rilievo di gestione del figlio. La qualifica del servizio SCM, l'ammissione R4 e la validazione scientifica restano aperte.

Due esecuzioni hanno prodotto lo stesso SHA-256 f06062d9a4fb5f03148c5a3a76d39ba94228f68d3c5ee1ff16d276c1214fbce7. Riprodurre con Node su DSG-Shared avviando `collauda-figlio.cjs` dalla directory del banco. Nessun avvio di PixInsight o accesso al registro canonico da parte della prova Node.
