# BKL-046 — Profili stellari DECam verificati sui pixel esclusi

Per quattro stelle S12 in ciascun campo e tre visite, i profili circolari vengono adattati su metà dei pixel e valutati soltanto sull'altra metà. Il fondo locale è stimato nell'anello esterno. Il punteggio è la somma dei quadrati dei residui divisa per la somma dei quadrati del segnale osservato dopo sottrazione del fondo.

| Campo | Punteggio mediano nelle ali, gaussiana | Punteggio mediano nelle ali, Moffat | Moffat migliore nelle ali |
| --- | ---: | ---: | ---: |
| M83 | 0,784 | 0,780 | 10/12 |
| NGC 1365 | 0,099 | 0,029 | 12/12 |

Sul cerchio intero Moffat è migliore in 7/12 ritagli M83 e 12/12 NGC 1365. In M83 il punteggio mediano sull'intero cerchio è 0,468 per gaussiana e 0,472 per Moffat. Il vantaggio nelle ali non si traduce quindi in un guadagno mediano sul cerchio intero in quel campo.

Le griglie per centro e larghezza sono limitate. In NGC 1365 tutti i 24 fit parziali per modello toccano almeno uno dei limiti. In M83 questo accade in 18/24 fit gaussiani e in 17/24 Moffat. Questo impedisce di interpretare i parametri migliori come stime fisiche convalidate. I pixel esclusi sono correlati ai pixel di fit e condividono la stima di fondo. Non si generalizza il confronto oltre questi ritagli. Replica identica byte per byte.
