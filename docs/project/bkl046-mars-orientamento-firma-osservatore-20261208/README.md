# BKL-046 · Firma delle osservazioni MARS/ZTF

Il firmatario usa DPAPI CurrentUser e confronta la chiave Ed25519 derivata con la chiave pubblica attestata. Verifica prima di ogni firma l'ammissione, il claim, l'impronta della richiesta e la validità temporale. Usa il runtime Node vincolato e un canale locale anonimo. Conclude la sessione dopo tre firme e rifiuta i duplicati. Il modulo di collegamento consegna la funzione di firma all'osservatore indipendente.

Su DSG-Shared, la chiave temporanea è stata protetta e aperta nello stesso account di prova. Il verificatore dell'emittente ha convalidato tre messaggi effettivamente firmati. Il banco ha respinto una quarta firma, un duplicato, un claim difforme, una chiave diversa, un blob alterato e una richiesta scaduta. Nessuna chiave operativa è stata letta. Restano la prova SCM combinata e l'attestazione della chiave effettiva associata al soggetto e al piano finale. Nessuna ammissione di produzione e nessun avvio PixInsight.
