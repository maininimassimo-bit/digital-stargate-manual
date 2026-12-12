# BKL-046 — componente firmatario DECam

Il firmatario e il verificatore usano la stessa verifica di trust, firme ARB/RQ, soggetto, iscrizione e operatore. Il firmatario confronta una richiesta di avvio con l’ingresso preparato, oppure una richiesta di chiusura con l’identità della finestra, il permesso di avvio consumato e gli hash della ricevuta e dello screenshot. Controlla la stessa prenotazione prima e dopo l’uso della chiave. Registra l’azione su NTFS prima di firmare, così la stessa iscrizione e azione non possono essere emesse due volte, anche dopo aver ricreato l’istanza del firmatario.

Undici casi hanno verificato l’interoperabilità con il verificatore e i rifiuti. Una deriva mentre il firmatario lavorava ha impedito la consegna della firma e lasciato consumato il tentativo. Una chiave diversa dall’operatore attestato è stata respinta.

Il collaudo usa chiavi temporanee e osservazioni simulate per materiale di avvio, finestra e ricevuta. La custodia effettiva di servizio e i collegamenti alle fonti operative devono essere installati e qualificati. Nessuna autorizzazione di produzione, richiesta di ammissione o esecuzione PixInsight.
