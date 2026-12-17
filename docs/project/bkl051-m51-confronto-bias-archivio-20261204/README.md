# BKL-051 — Confronto spaziale fra bias d'archivio e flat M51

Sono state confrontate cinque coppie di bias del 14 ottobre 2026 con cinque coppie di flat L-Pro M51 del 22 marzo 2026, usando i medesimi 336 blocchi del rivelatore. I flat riproducono esattamente il controllo precedente. I bias servono da confronto descrittivo indipendente dalla correzione di scala dei flat. I file sono riletti per SHA-256 prima della decodifica.

La varianza delle differenze dei bias sull'intero frame va da 719 a 749 ADU². Fra il primo e l'ultimo quartile del segnale dei flat, la varianza mediana locale sale da 252.464 a 278.894 ADU² nei flat e da 699 a 728 ADU² nei bias. Le mappe di varianza dei due gruppi hanno correlazione 0,339 sulle stesse coordinate. La correlazione con il segnale dei flat è 0,981 per le varianze dei flat e 0,341 per quelle dei bias.

Il riscontro documenta una componente spaziale comune e un'associazione molto più forte del segnale con la varianza dei flat. Con acquisizioni distanti 206 giorni, il confronto non consente di sottrarre fisicamente le varianze, stimare il guadagno del sensore o usare i bias di ottobre come correttivo dei flat di marzo.

Le due esecuzioni hanno prodotto JSON identici e archiviati su K:. SHA-256 `0132a4281fe8d0b0d99c411884576a75d493e141ad345322c0723a6d35c54c73`. R4 invariato. Nessun avvio PixInsight o chiusura scientifica.
