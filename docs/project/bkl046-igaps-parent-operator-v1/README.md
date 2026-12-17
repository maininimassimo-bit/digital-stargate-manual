# BKL-046 — Operatore del padre IGAPS

Il bridge conserva le evidenze controllate della prenotazione R4 e le passa all'operatore che firma i sei comandi in sequenza verso lo stesso processo padre. Il launcher usa la directory di dispatch della richiesta per il ticket e attende la conferma delle due copie e l'uscita del padre prima del rilascio.

Il collaudo del trasporto usa il codice R4 installato con registro isolato, un padre Python reale e una finestra testimone. Il caso positivo rilascia la prenotazione della replica. Comando fuori sequenza, firma estranea e conferma di archivio respinta mantengono trattenuta la prenotazione di prova. In questo collaudo la conferma di archivio è simulata. La rilettura effettiva su H: e sul volume ospitato da K: è coperta dal collaudo del padre v2.

L'avvio di produzione respinge un riferimento a un altro fascicolo e una policy con impronta errata. Il nuovo collegamento del launcher va ancora verificato integralmente insieme ai callback scientifici, al profilo Qt e al coordinatore. Le approvazioni ARB e RQ devono riferirsi al pacchetto integrato. Nessuna ammissione canonica e nessun avvio di PixInsight durante questi test.