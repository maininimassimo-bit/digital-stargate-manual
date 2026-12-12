# BKL-046 · 30 Dor A826, cubo della posa cielo e riscontro ESO QC1

Il cubo pubblico ADP.2016-07-14T14:17:17.849, target SKY_for_30_Dor_A, deriva dallo stesso grezzo MUSE.2014-08-19T08:39:12.569 usato per il modello esterno sottratto ad A826. Il DataLink identifica il grezzo, l'immagine a luce bianca, il log separato e l'anteprima. La tabella delle righe, il continuo e lo spettro intermedio non compaiono tra i prodotti collegati. Il ritaglio SODA conserva l'intero campo del cubo da 6551 a 6587 Å. [DataLink ESO del cubo cielo](https://archive.eso.org/datalink/links?ID=ivo%3A%2F%2Feso.org%2FID%3FADP.2016-07-14T14%3A17%3A17.849)

Il cubo pubblico ha un fit proprio, prodotto da muse_scipost con skymodel_fraction=0,5 e offset del fit +0,031541 Å. Il modello esterno usato da A826 proviene da muse_create_sky e il suo log riporta +0,031523 Å. Le quattro pose A826 caricano entrambe le tabelle esterne. QC1 registra 44 per il campo sky_NLINES e un totale del continuo di 828632,891924 per tre pose A826. La quarta ha il valore sentinella −999 e mostra il nome della tabella delle righe nel campo sky_file. Il log resta la fonte per confermare entrambi gli ingressi della quarta posa. Il totale QC1 non fornisce il continuo locale al doppietto OH o le sue intensità adattate. [Catalogo QC1 MUSE dei cubi singoli](https://archive.eso.org/qc1/qc1_cgi?action=qc1_browse_table&table=muse_sci_single)

| Contrasto centrale rispetto alle bande simmetriche | Cubo cielo calibrato | A826 calibrato |
|---|---:|---:|
| Mediana su campo valido, bande a ±1,25 Å | −9,64 | +28.332,43 |
| Mediana su campo valido, bande a ±2,50 Å | −28,67 | +74.380,43 |
| Mediana nel quartile di continuo più debole, bande a ±1,25 Å | −28,56 | +15.809,52 |
| Mediana nel quartile di continuo più debole, bande a ±2,50 Å | −78,40 | +38.697,89 |

I valori sono in 10⁻²⁰ erg s⁻¹ cm⁻² Å⁻¹ per pixel. I centri del canale nei due cubi differiscono di 0,000977 Å. I confronti sono distribuzioni su campi distinti. Nel cubo cielo il quantile 10–90% del primo contrasto va da −252,71 a +440,96. I punteggi per pixel basati sulla varianza diagonale sono descrittivi e non rappresentano test di significatività con covarianza. Il cubo cielo aggiunge un controllo calibrato sugli effetti della sua riduzione. Il flusso sottratto nel modello esterno A826 e il contributo di cielo alla depressione locale restano da determinare.

I file ESO e i rapporti sono conservati su H. Due esecuzioni hanno prodotto rapporti con SHA-256 4155a11152bb1a383716f9b5c470f08e325faeccf88efb02d7c5c10b94559e4d. Nessuna prova nativa e nessuna chiusura scientifica.
