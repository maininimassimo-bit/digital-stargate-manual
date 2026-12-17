# BKL-046/BKL-051 — verifica del binding comune con firme di prova

Il verificatore applica un soggetto comune firmato da due chiavi di prova distinte. Controlla l'impronta di CURRENT.json, il manifesto comune, le 11 sorgenti esatte e il collegamento di RQ alla ricevuta ARB. CURRENT.json conserva l'impronta di coordinator.py. Il soggetto operativo F06 viene verificato separatamente, senza riutilizzare il campo dell'eseguibile.

Il caso nominale usa le 11 sorgenti della candidata R11/F06 con il modulo F06 interno aggiornato. Undici casi negativi respingono incongruenze di soggetto, directory di stato, manifesto, sorgenti, firme, collegamento RQ, campi JSON o trust. Le due repliche producono gli stessi esiti. Il banco usa file mappati in memoria e chiavi temporanee.

Il verificatore resta da integrare nei due entry point con i pin attestati. L'identità dei file del registro, il binding operativo, i mandati, l'installazione e l'ammissione rimangono da qualificare. Nessun coordinatore canonico avviato e nessuna esecuzione PixInsight.

Riproduzione con Node, collauda.cjs, la cartella della candidata R11/F06 e quella della correzione del modulo F06 interno.