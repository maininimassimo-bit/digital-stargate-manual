# BKL-046 · Confronto FLT/FLC appaiato su GRW+70°5824

Ho acquisito da MAST i 24 FLT corrispondenti esattamente ai 24 FLC già usati. I due prodotti di ciascuna posa coincidono per esposizione, chip, geometria, calibrazione fotometrica, flat e versione CALWF3. PCTECORR è COMPLETE nei FLC e PERFORM nei FLT del campione, coerentemente con i distinti prodotti corretti e non corretti descritti da STScI. Il confronto riguarda l’effetto netto dei due prodotti. La pipeline include riferimenti specifici per la correzione CTE. [Modello CTE WFC3](https://hst-docs.stsci.edu/wfc3dhb/chapter-6-wfc3-uvis-charge-transfer-efficiency-cte/6-4-the-pixel-based-model) · [Ricevuta MAST](acquisizione.json)

Ho riprodotto le aperture FLC e mantenuto centratura, pixel area map, raggi 5 e 10 pixel e mediana dell’anello. La mediana nel confronto appaiato usa soltanto i pixel di fondo validi in entrambi i file. Tutte le 24 pose conservano entrambe le aperture e supporto comune sufficiente. [Protocollo](protocollo.json)

Su 96 confronti di colore fra visite dello stesso chip, il cambio di prodotto altera lo scarto con mediana assoluta di 0,067 mmag e massimo di 0,431 mmag. Restano sopra tre volte la stima di rumore le stesse 18 valutazioni. La soglia è la stima di riferimento dei FLC, mantenuta fissa per confrontare le configurazioni. I confronti condividono visite e colori e non sono osservazioni statisticamente indipendenti. [Riscontro](riscontro.json) · [Stima di rumore](../bkl046-wfc3-grw70-visit-noise-v1/README.md)

Il confronto riduce l’incertezza sull’effetto dei prodotti FLT/FLC in questo campione. L’inferenza sulle componenti residue e l’asse FILTER_COLOR/2 restano aperti. La replica offline usa i 24 FLT inclusi nell’archivio e riproduce il rapporto byte per byte.
