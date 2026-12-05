# BKL-046 — Continuità del peer dopo l'ammissione

Il launcher può assegnare al peer grafico la finestra della prenotazione R4 con un messaggio firmato dall'operatore. L'assegnazione vincola la sfida di preflight, la richiesta, la sessione, la prenotazione, le impronte dei record R4 e le due identità di processo. Lo stesso peer firma le impronte dei sei artefatti della finestra dopo la chiusura. Il verificatore rilegge gli artefatti e controlla la firma con la stessa chiave pubblica verificata nel preflight.

Il collaudo ha usato schermata, console e azione di chiusura archiviate dal testimone reale v635. L'assegnazione, la precedente disponibilità e le firme sono state generate con chiavi di prova. Il caso integro ha verificato sei artefatti. Dieci casi negativi hanno verificato il rifiuto di peer, assegnazione, sfida, figlio, prenotazione e record originali incongruenti, scadenza, schermata o azione alterata e file aggiuntivi. Anche il riuso presso firmatario o verificatore è stato respinto.

Restano da collegare l'assegnazione firmata e la ricevuta al launcher e da collaudare lo stesso peer dal preflight alla chiusura in un'unica prova isolata. PixInsight è rimasto chiuso e nessuna ammissione è stata richiesta.

[Riscontro](riscontro.json) · [Verificatore](continuita.cjs) · [Collaudo](collauda.cjs)
