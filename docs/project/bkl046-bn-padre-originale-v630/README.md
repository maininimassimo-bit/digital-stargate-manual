# BKL-046 — Custodia del processo figlio nel padre vincolato a R4

Il collaudo unisce la barriera FD3 e lo staging v616 con la verifica dell'eseguibile e dell'uscita dallo stesso handle Win32 v618. Il padre rilegge la prenotazione sotto il custode R4 e verifica l'impronta dello script prima di costruire il comando nativo. Il figlio eseguito dal banco è un testimone Python.

| Caso | Uscita del figlio | Rilascio nel registro isolato |
| --- | ---: | --- |
| Richiesta integra | 0 | Una chiamata, confermata dalla rilettura |
| Impronta richiesta alterata | Nessun avvio | Zero chiamate, prenotazione trattenuta |
| Figlio con errore | 37 | Zero chiamate, prenotazione trattenuta |

Il banco passa al custode un registro isolato e simula il conteggio dei reperti nel caso positivo. La qualifica del launcher richiede ancora l'integrazione con l'osservatore grafico e la custodia reale degli XISF. Il comando PixInsight è stato costruito e verificato senza eseguirlo. Nessuna ammissione al registro di produzione.

[Rapporto](riscontro.json) · [Padre](padre.py) · [Banco di prova](collauda.cjs)
