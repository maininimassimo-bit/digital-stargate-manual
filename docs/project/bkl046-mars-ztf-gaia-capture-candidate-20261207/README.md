# BKL-046 MARS/ZTF — ricevuta dell'osservazione Gaia nel candidato PJSR v5

Il candidato passa all'adattatore padre la rappresentazione ASCII esatta da custodire. Comprende identità del tentativo, letture Gaia prima e dopo le ricerche, identificativi dei 17 coni e conteggi delle sorgenti e degli spettri validi. Il chiamante confronta dimensione e SHA-256 della ricevuta del padre con i byte prodotti prima di consegnare l'esito allo stadio SPFC.

La replica usa l'adattatore padre e l'API Gaia simulati. Una ricevuta per una richiesta estranea, una ricevuta con dimensione diversa e l'assenza del pin vengono respinte prima di SPFC e dell'apertura della pipe. I controlli Gaia precedenti e la sequenza terminale M20 sono stati ripetuti. Due assemblaggi dai sorgenti vincolati producono gli stessi byte.

Il codice tratta la ricevuta come impegno sui byte. Restano da verificare la scrittura esclusiva e la rilettura dal medesimo handle nell'adattatore padre del launcher, il profilo Gaia effettivo e la prova scientifica ammessa. Nessun avvio di PixInsight o ammissione canonica.
