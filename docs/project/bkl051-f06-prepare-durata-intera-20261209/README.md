# BKL‑051 · Allineamento del limite M51 dopo ARB

L’ARB ha respinto la replica `ca57929f…9cfb8`. Node accettava durate con notazione decimale o esponenziale e chiavi duplicate. Accettava anche tre durate intere concordi diverse dai 240 secondi fissati nel materiale M51. Il padre Python avrebbe rifiutato questi ingressi dopo i controlli Node.

L’ingresso della replica aggiornata richiede esattamente 240 secondi e controlla la forma intera nei byte del descrittore, del piano e dell’autorizzazione. Rifiuta chiavi duplicate anche se una è scritta con escape Unicode. Conserva il confronto con l’impronta del piano e applica i controlli prima di configurare l’operatore. I collaudi riproducono ogni rilievo ARB con dati di prova.

Questa replica usa una radice di fiducia di prova. Il riscontro integrato verifica lo stesso soggetto in Node e Python e il riallineamento del candidato `CURRENT`. La nuova revisione ARB è richiesta. Nessuna ammissione R4 o esecuzione PixInsight.
