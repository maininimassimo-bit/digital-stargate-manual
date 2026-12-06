# BKL-046 · Fotometria Square affine e riferimento Gaia DR4 su M42

Il controllo usa il flusso verde dei RAW di M42 e gli spettri Gaia DR4 integrati nella risposta verde Canon 40D pubblicata. Sono confrontate le quattro combinazioni di geometria e pixfrac sullo stesso supporto. Per ogni combinazione si fissa un solo punto zero sulle stesse 16 stelle di calibrazione. La valutazione usa 21 stelle non variabili fuori fit. Il punto zero è ricalcolato anche omettendo ciascuna stella di calibrazione.

| Geometria | Pixfrac | Mediana dello scarto assoluto | P90 dello scarto assoluto |
| --- | ---: | ---: | ---: |
| Centri | 0,7 | 0,03337 mag | 0,26957 mag |
| Affine | 0,7 | 0,03300 mag | 0,27027 mag |
| Centri | 1,0 | 0,03459 mag | 0,27182 mag |
| Affine | 1,0 | 0,03455 mag | 0,27174 mag |

Con pixfrac 0,7 l'affine cambia il P90 di +0,00070 mag e migliora lo scarto individuale per 10 stelle su 21. Con pixfrac 1,0 lo cambia di −0,000074 mag e migliora 9 stelle su 21. Per pixfrac 1,0 il segno del cambiamento del P90 dipende dalla stella di calibrazione omessa. Con l'affine completo, passare da pixfrac 1,0 a 0,7 riduce il P90 di 0,00148 mag e migliora 11 stelle su 21. Il P90 della sola incertezza casuale Gaia propagata è circa 0,00429 mag.

Due repliche coincidono. La risposta di laboratorio non comprende la risposta dell'esemplare, l'ottica o l'atmosfera di queste acquisizioni. APASS lascia tre sole stelle di verifica e nessuna per la calibrazione ai limiti fissati. Pan-STARRS1 non fornisce abbinamenti accettati entro un secondo d'arco. Il confronto usa quindi un riferimento spettrofotometrico esterno con una trasformazione modellata. Restano aperti la calibrazione assoluta dell'insieme strumentale e il riscontro nel processo nativo.
