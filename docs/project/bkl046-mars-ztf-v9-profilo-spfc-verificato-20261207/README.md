# BKL-046 MARS/ZTF — profilo XSPD richiesto dal supervisore SPFC

Ogni controllo spettrale SPFC consuma una distinta esportazione XSPD già validata dal padre. La verifica associa operazione, prenotazione, sessione, campo, fase, invocazione e FITS. Ricontrolla l'identità NTFS dell'artefatto trattenuto e richiede che il contenuto corrisponda al catalogo con il filtro ZTF r e la QE unitaria. L'ordine è Orion prima e dopo, poi M20 prima e dopo. Uno scarto ferma il tentativo prima della consegna di una baseline a MARS.

La replica usa lo stesso processo originale sulle due pipe SPFC. Il padre usa il verificatore semantico XSPD effettivo, legge il catalogo installato e la curva ZTF archiviata e custodisce esportazioni e XISF su NTFS. Le esportazioni vengono prodotte dal banco con il profilo atteso, con una variante QE alterata. Il caso nominale consuma tutti e quattro i riscontri e verifica Orion e M20. I controlli respingono QE alterata, esportazione assente o estranea, FITS diverso e riuso. Le API FilterManager e SPFC restano simulate.

Restano l'integrazione con l'host PixInsight completo e lo stadio MARS, il collaudo SCM, le revisioni ARB e RQ del launcher completo e l'ammissione R4 per la prova scientifica. Nessun avvio PixInsight o chiusura scientifica.
