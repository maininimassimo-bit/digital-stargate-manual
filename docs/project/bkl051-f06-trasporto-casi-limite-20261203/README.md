# BKL-051 F06 — Casi limite del trasporto Node

Su DSG-Shared, un processo testimone Node verifica il modulo originale di trasporto del candidato F06. Il soggetto, il manifest e il modulo vengono confrontati con le impronte del pacchetto già archiviato. Il comando esercitato è STATUS. Nessuna modifica al launcher.

| Caso | Esito |
| --- | --- |
| Risposta frammentata nel mezzo di un carattere UTF-8 | Una risposta ricomposta e accettata |
| Risposta valida subito prima dell'uscita | Una risposta accettata e uscita zero |
| Uscita senza risposta | ORIGINAL_PARENT_EXIT |
| Risposta dopo il timeout | Timeout, byte conservati nel log e zero risposte accettate |
| Risposta oltre il limite di lunghezza | RESPONSE_TOO_LARGE e zero risposte accettate |
| Due righe di risposta nello stesso blocco | UNSOLICITED_RESPONSE e zero risposte accettate |
| Sequenza UTF-8 non valida | Errore di decodifica e zero risposte accettate |
| Diario dei comandi non scrivibile | Comando fermato prima dell'invio |

Dopo ciascuno dei sei rifiuti il trasporto respinge un ulteriore invio. Le due repliche hanno prodotto JSON identici. SHA-256 `dfc06ca0ea2a2440f9c7e240f5e12f274cfe17389288b09e5f779bf26f2cdaf6`. L'impronta di active.json del coordinatore coincide prima e dopo.

Il collaudo isola il protocollo di trasporto. Restano da attestare fiducia e ricevute sul soggetto di produzione, poi verificare il launcher con il preflight e l'ammissione R4. Nessuna richiesta START o ammissione e nessun avvio PixInsight.
