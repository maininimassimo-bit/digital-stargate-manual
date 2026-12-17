# BKL-046 · Trasferimento dei centroidi tra due visite di 47 Tucanae

La prova confronta la posa F606W da 35 s di GO-11452 con le quattro pose F606W da 350 s già fissate di GO-11444. Le visite sono separate da circa 2,2 giorni. Per ciascuna delle 16 combinazioni di esposizione e chip ho verificato gli stessi ID Gaia su supporto comune ai tre metodi. La traslazione per posa e chip usa soltanto ancore separate. L'analisi sottrae lo spostamento per sorgente previsto tra le epoche con moto proprio e parallasse geocentrica. Gli scarti sono misurati nel piano della posa da 35 s.

| Posa GO-11444 | Chip 35 s → chip 350 s | Coppie comuni | P90 picco / 5×5 / 7×7 |
|---|---|---:|---:|
| iabj01yuq | UVIS1 → UVIS1 | 196 | 0,302 / 0,198 / 0,076 px |
| iabj01yuq | UVIS2 → UVIS2 | 178 | 0,260 / 0,175 / 0,072 px |
| iabj01yvq | UVIS1 → UVIS1 | 193 | 0,305 / 0,199 / 0,078 px |
| iabj01yvq | UVIS2 → UVIS2 | 155 | 0,252 / 0,175 / 0,074 px |
| iabj01yzq | UVIS1 → UVIS1 | 26 | 4,121 / 2,772 / 3,512 px |

Undici confronti hanno meno delle 20 coppie richieste. Nei quattro confronti con 722 occorrenze, gli scarti oltre 0,25 px scendono da 134 con il metodo al picco a 10 con la finestra 7×7. Nel quinto confronto, tutte le 26 coppie superano 0,25 px per tutti e tre i metodi. Il risultato conserva il caso sfavorevole e ogni confronto sotto soglia. Le occorrenze condividono la posa di riferimento e alcune sorgenti ricorrono tra confronti.

Le due visite appartengono a programmi distinti sullo stesso campo, con WCS d'archivio allineate a Gaia eDR3. La selezione garantisce la separazione degli ID per il nostro fit, mentre la corrispondenza con il fit d'archivio resta incerta. Il P90 più favorevole descrive il sottocampione valutato. Resta da qualificare la regola che riconosce le associazioni incerte prima di usare il centratore. Il replay è identico byte per byte. Zero chiusure scientifiche e zero prove PixInsight.
