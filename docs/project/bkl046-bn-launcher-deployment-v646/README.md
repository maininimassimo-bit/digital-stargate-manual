# BKL-046 — Launcher e ancoraggio del deployment installato

Il launcher misura su DSG-Shared le impronte del runtime effettivo, del proprio eseguibile, della matrice e dell'osservatore. Ricava avvio e sessione da Windows. Il percorso candidato legge dal registro macchina le impronte del descrittore e del provider, poi confronta i byte locali prima di caricare l'autorità. Il verificatore controlla piano, firme, scadenze e identità del firmatario. L'assemblaggio espone solo l'audit da riga di comando.

Il collaudo ha usato il launcher e il runtime effettivi con chiavi di prova. Tredici scenari hanno verificato l'ingresso, compreso il rifiuto di una richiesta già usata e di dodici configurazioni alterate o scadute. Il percorso installato ha rifiutato l'invocazione prima dell'ammissione poiché l'ancoraggio macchina è assente e R4 conserva la prenotazione MARS. L'impronta di active.json è stata verificata prima e dopo.

Restano da revisionare il soggetto eseguibile completo e il provider di produzione. La verifica end-to-end con l'ancoraggio installato e la riconciliazione MARS sono prerequisiti della richiesta di ammissione canonica. Nessuna installazione dell'ancoraggio e nessun avvio PixInsight.

[Riscontro](riscontro.json) · [Launcher](launcher.cjs) · [Ingresso](ingresso.cjs)
