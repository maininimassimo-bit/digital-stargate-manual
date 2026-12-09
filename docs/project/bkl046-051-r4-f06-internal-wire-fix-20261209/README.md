# BKL-046/BKL-051 — chiusura dell'ingresso diretto F06 in replica

ARB e RQ hanno approvato il precedente pacchetto R11/F06 nel solo perimetro di collaudo offline. Entrambe le revisioni lasciano bloccata la produzione. Il modulo F06 era ancora eseguibile direttamente come guardian per operazioni legacy, fuori dall'ingresso con custodia. Il sorgente esatto punta per default al registro canonico R4. Nessuna chiamata a quell'ingresso è stata effettuata sui file installati.

Nella nuova copia il modulo è solo interno. Tre forme di invocazione diretta sono rifiutate prima di stato, processi o inventario. Il percorso F06 con custodia continua a superare gli otto casi con firme di prova. I sei casi di contesa e trattenuta con R11 passano su una replica NTFS. La prova ha usato una copia locale con gli stessi hash perché la custodia rifiuta l'alias SMB come previsto.

La correzione ha nuove impronte per il modulo e per guarded-entry.py. Richiede la propria revisione e un nuovo binding. Il contratto allegato distingue l'impronta dell'eseguibile dalla revisione del soggetto F06. Qualifica del rilascio dopo arresto, autorità, installazione e ammissione canonica restano aperte. Nessun avvio PixInsight.
