# BKL-046 · Ricorrenza dei pixel caldi nei nuclei del programma WFC3 12698

Ho riprodotto il numero di pixel marcati e la maschera DQ aggregata in ciascuno dei 41 nuclei respinti dalla centratura fra bande. Uso le stesse regioni 7×7 e converto le coordinate in coordinate fisiche del chip a partire dagli offset LTV, mantenendo il segno e senza ricampionare. Il bit 16 indica pixel caldi. I bit 256 e 2048 identificano le due segnalazioni di saturazione UVIS. [Tabella DQ STScI](https://hst-docs.stsci.edu/wfc3ihb/appendix-e-reduction-and-calibration-of-wfc3-data/e-2-the-stsci-reduction-and-calibration-pipeline) · [Protocollo](protocollo.json)

Le 70 occorrenze del bit 16 corrispondono a 16 coordinate fisiche distinte. Tre ricorrono in più visite, due su UVIS1 e una su UVIS2, e compaiono complessivamente in 35 delle 41 pose respinte. Una stessa coordinata arriva a tre visite. Dodici coordinate sono marcate in più bande. Nei nuclei esaminati non compare alcun flag di saturazione. [Riscontro](riscontro.json)

Il campione è condizionato ai 41 rifiuti e misura la ricorrenza, senza stimare la prevalenza dei pixel caldi sul rivelatore. I criteri DQ restano invariati. FILTER_COLOR/2 rimane aperto.

