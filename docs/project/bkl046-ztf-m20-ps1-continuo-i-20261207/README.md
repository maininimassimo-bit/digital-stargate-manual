# BKL-046 · Controllo con PS1 i sul campo ZTF etichettato M20

Il confronto aggiunge il coadd PS1 i del campo 0775.080 a PS1 r, quattro notti ZTF r e SHASSA. Le immagini science e weight usano cutout di 4600 pixel centrati a RA 269,8563740082° e Dec −24,6630973855°. La maschera nativa UInt16 proviene dallo stesso stack i. Il programma proietta separatamente science, weight e maschera, usa solo campioni finiti con peso positivo e maschera zero e richiede almeno 20 campioni comuni su 25 per cella ZTF. Restano 1.248 delle 1.296 celle r originali e 371 pixel SHASSA distinti. I pixel SHASSA vicini possono condividere segnale.

Sullo stesso supporto per entrambi i modelli, un piano affine viene stimato sui tre quadranti di addestramento. Il secondo modello aggiunge l'intensità PS1 i come covariata lineare e rimuove il contributo stimato anche da SHASSA. Si misura Spearman nel mosaico dei quadranti lasciati fuori. Nelle due aperture larghe (160 px), la relazione ZTF r–SHASSA resta pressoché stabile, circa 0,48→0,48 nella centrale e 0,62→0,63 nella periferica. Per PS1 r i valori corrispondenti sono 0,09→0,11 e −0,12→0,00. L'apertura periferica stretta ha solo 19 pixel SHASSA e va letta insieme alle esclusioni per quadrante. I risultati limitano la spiegazione basata su una componente lineare associata a PS1 i.

PS1 i è una banda larga dello stesso rilievo di PS1 r. È un proxy del continuo e manca ancora una misura indipendente e calibrata del continuo vicino a Hα con risposta angolare confrontabile. La regressione lineare non cattura variazioni spaziali di colore. Il controllo è offline e lascia aperto il criterio scientifico.

Il pacchetto H/K conserva science, weight, maschera nativa, elenco MAST e impronte. I due replay hanno dato byte identici. Con i tre FITS accanto a confronta.py, eseguire `python -I -S -B confronta.py <radice-fonti-BKL046> <scratch> <riscontro-nuovo.json>`.

- [Servizio MAST per i ritagli PS1](https://outerspace.stsci.edu/spaces/PANSTARRS/pages/298812251/PS1%2BImage%2BCutout%2BService)
- [Confronto originale su SHASSA](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/269eba3ff6f9e207d40ab8149bd939bd54872a18)
