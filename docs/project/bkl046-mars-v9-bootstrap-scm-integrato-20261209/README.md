# BKL-046 MARS v9, bootstrap SCM della candidata integrata

La configurazione osservata di DSGMarsV13Operator punta al precedente commissionamento. Il servizio risulta disabilitato. Il percorso dell'orientamento previsto dal verificatore d'installazione non era presente.

Il nuovo avvio-protetto.py usa i quattro pin dell'ImagePath già previsto per rileggere loader, manifesto, piano e fiducia. Il loader verifica i 59 membri. Il preflight richiede tutti i pacchetti di autorità, compreso ownerRaw, e lega il soggetto al manifesto prima di passare il piano al dispatcher effettivo. Il dispatcher conserva la propria verifica crittografica delle autorizzazioni e il controllo della prenotazione.

Il collaudo di replica raggiunge il confine del dispatcher effettivo e rifiuta sette condizioni, compresi piano alterato, trust estraneo e pacchetto owner assente. I pacchetti di autorità sono simulati e il callback di collaudo non chiama SCM. Il bootstrap non è installato. Per la produzione restano da preparare il piano con i pacchetti firmati, sottoporre i byte definitivi alle revisioni e verificare il percorso sotto token di servizio. PixInsight richiede l'ammissione R4.
