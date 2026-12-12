# BKL-046 · 30 Dor A826, calibrazioni originali per la mappa dell'IFU 24

Le quattro associazioni CalSelector concordano su TRACE_TABLE, WAVECAL_TABLE, GEOMETRY_TABLE e ASTROMETRY_WCS. Negli header FITS il nome originale di ciascun prodotto coincide con il rispettivo nome nel log di riduzione di A826. Le date di archiviazione dei prodotti possono quindi differire da quelle di generazione della calibrazione. [Associazioni ESO DataLink e CalSelector](https://support.eso.org/en-GB/kb/articles/archive-faq-getting-data-programmatic)

Il kit storico ESO per COMM2b e SV2 fornisce un controllo separato. Tutti gli elementi delle 11 colonne della tabella geometrica coincidono sulle 1.152 slice. La WCS astrometrica coincide nei coefficienti normalizzati e nelle coordinate ottenute su cinque punti di controllo. Nei quattro grezzi le intestazioni riportano rotatore in modalità SKY e angolo di posizione 0°. [Calibrazioni storiche MUSE](https://ftp.eso.org/pub/dfs/pipelines/muse/muse-pipeline-manual-2.10.16.pdf#page=155)

Il log A826 identifica la pipeline 1.6.1. Nei kit pubblici adiacenti 1.6 e 1.6.2 sono stati confrontati otto file sorgente relativi a tabelle di pixel, geometria, calibrazione in lunghezza d'onda, astrometria e ricette. Tutti e otto coincidono byte per byte. Il sorgente esatto 1.6.1 e la trasformazione effettiva dei singoli pixel non sono stati verificati. [Distribuzioni ESO MUSE](https://ftp.eso.org/pub/dfs/pipelines/muse/)

I FITS delle calibrazioni, i kit e i rapporti sono archiviati su H. Due esecuzioni hanno prodotto lo stesso riscontro. La verifica prepara la ricostruzione delle corrispondenze rivelatore–cubo e lascia aperta l'attribuzione della depressione H-alfa. Nessuna prova nativa e nessuna chiusura scientifica.
