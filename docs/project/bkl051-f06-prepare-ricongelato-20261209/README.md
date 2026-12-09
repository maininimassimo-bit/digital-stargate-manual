# BKL‑051 · Replica integrata PREPARE M51 da 240 secondi

La replica `v2/replica-offline` integra i due moduli Node corretti e ricostruisce il manifesto del launcher, il padre Python, l’indice delle sorgenti e i soggetti di revisione F06 e comune. La verifica del padre usa il modulo originario `review_subject` con il manifesto incorporato nella sorgente Python verificata. Node verifica le stesse impronte e respinge il soggetto precedente.

Il candidato `prepara-current.cjs` ammette, rispetto al soggetto F06 di partenza, le due impronte Node esatte della correzione e la variazione dei due manifesti Python. Il collaudo con chiavi effimere ricostruisce `CURRENT` e la policy in memoria. Respinge sia un modulo Node estraneo alla correzione sia le due impronte Node precedenti.

Le impronte della replica dipendono anche dal percorso e dalla fiducia di prova. Il congelamento per la produzione resta condizionato all’attestazione della radice e alle revisioni sui byte definitivi. I collaudi non hanno chiesto l’ammissione R4 né avviato PixInsight.
