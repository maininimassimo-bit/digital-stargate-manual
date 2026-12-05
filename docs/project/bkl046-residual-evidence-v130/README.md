# BKL-046 · Verifica di un offset WCS prima della misura in 47 Tucanae

Il confronto riprende i quattro FLC HST 11444 e le soglie della prova precedente. Stima uno spostamento intero comune sul solo gruppo di ancore Gaia, con una scansione ±12 px. Un massimo al bordo attiva la scansione ±24 px e conserva il primo risultato. Le stelle di verifica non entrano nella scelta dell'offset. I due metodi a finestra fissa e il metodo basato sul picco misurano con le stesse soglie precedenti.

| Posa rispetto a iabj01yuq | Chip | Coppie valide prima → dopo | Esito rispetto al minimo di 20 |
|---|---|---:|---|
| iabj01yvq | UVIS1 | 174 → 169 | valutato |
| iabj01yvq | UVIS2 | 148 → 145 | valutato |
| iabj01yxq | UVIS1 | 13 → 18 | insufficiente |
| iabj01yxq | UVIS2 | 9 → 9 | insufficiente |
| iabj01yzq | UVIS1 | 17 → 19 | insufficiente |
| iabj01yzq | UVIS2 | 8 → 14 | insufficiente |

Nella coppia valutata, si mantengono 166 stelle comuni a entrambe le procedure su UVIS1 e 139 su UVIS2. Sulla medesima intersezione, il P90 della finestra 7×7 passa da 0,095 a 0,196 px su UVIS1 e da 0,072 a 0,198 px su UVIS2. La variante a offset comune non risolve la copertura e peggiora questo endpoint sui riferimenti appaiati. Non la si usa come correzione operativa.

Gli header SCI di tutti e quattro i FLC riportano `IDC_2731450pi-FIT_IMG_GAIAeDR3`. La separazione per ID è verificata per le nostre stime. La sovrapposizione dei riferimenti con il fit astrometrico già presente nei prodotti resta sconosciuta. Il confronto testa i centri sulla geometria distribuita in archivio; resta da qualificare una WCS di base con riferimento indipendente e una replica in un'altra visita.

La replica produce gli stessi byte e il verificatore ricostruisce i percentili sulle stelle comuni. Zero esecuzioni native e zero chiusure scientifiche.
