# BKL-046 MARS — Inventario Gaia DR3/SP su DSG-Shared

I quattro file Gaia DR3/SP Small Set 1.0.0 sono presenti su H: e coincidono per dimensione e SHA-256 con l'elenco della distribuzione PixInsight già archiviato. Sono stati riletti integralmente 11.931.608.848 byte. È escluso dall'inventario il frammento di download con suffisso partial-edge. [Distribuzione PixInsight](https://pixinsight.com/dist/index.html)

Gli header XPSD dichiarano GaiaDR3SP 1.0.0, 34.468.373 sorgenti complessive e intervalli di magnitudine contigui da −2,00 a 25,59. Sono proprietà dichiarate dai file. La disponibilità degli spettri nelle aree Orion e M20 e la selezione del sottoinsieme effettivo in SPFC restano da verificare.

Il file core-001-pxi.settings letto su DSG-Shared non contiene riferimenti ai quattro nomi. Il wrapper installato interroga Gaia con get-info per DR3/SP e controlla isValid. Tale chiamata non è stata eseguita, perciò l'inventario non attesta che il profilo selezionato abbia caricato l'edizione. La verifica operativa dovrà legare l'edizione effettiva e la risposta ZTF r allo stesso soggetto scientifico revisionato.

Nessuna modifica a PixInsight, nessuna richiesta di ammissione R4 e nessun nuovo avvio. Il riscontro completo su H: ha SHA-256 `8808c6c15868f9f0e43a0dacc81cab521b741153b1821915f6b867bd80e15e8d`.
