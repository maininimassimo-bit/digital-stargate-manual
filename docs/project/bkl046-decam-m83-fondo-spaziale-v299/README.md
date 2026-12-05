# BKL-046 — Fondo spaziale sul CCD S12

Per ciascuno dei 24 ritagli si confrontano un fondo costante, un piano affine e una superficie quadratica. L'errore del fondo è misurato sui pixel dell'anello tenuti fuori dal fit a turno. Il modello usato per sottrarre il fondo nell'apertura è stimato separatamente sull'intero anello. I flussi del fondo costante riproducono esattamente il riferimento v298.

| Campo e metrica | Costante | Affine | Quadratico |
| --- | ---: | ---: | ---: |
| M83, errore mediano sui pixel esclusi (unità rivelatore) | 13,41 | 13,63 | 14,16 |
| M83, massimo contrasto differenziale (mag) | 0,3654 | 0,6405 | 3,7379 |
| NGC 1365, errore mediano sui pixel esclusi (unità rivelatore) | 28,66 | 32,17 | 15,08 |
| NGC 1365, massimo contrasto differenziale (mag) | 0,0191 | 0,0189 | 0,0210 |

L'errore di previsione riportato è la mediana delle mediane dei 12 ritagli per campo. In M83 entrambi i modelli spaziali peggiorano il risultato fotometrico nel campione fissato. In NGC 1365 la migliore previsione nell'anello del quadratico non si traduce in un contrasto più stabile. Il test sull'anello verifica l'interpolazione fra pixel vicini. Il fondo sotto la stella resta un'estrapolazione. Replica identica byte per byte.
