# BKL-046 · SMP31 · Riempimento empirico nelle pose realmente sature

Si usano i 17 kernel non negativi già stimati sulle stelle, senza
scegliere il kernel usando i residui della nebulosa. L'operatore
riporta il kernel dalla griglia tangente locale alla griglia dei
pixel nativi con distribuzione bilineare che conserva massa e
primo momento. Si confrontano il gaussiano originario, un
gaussiano riportato con lo stesso operatore e il kernel empirico.
Ogni variante riempie esclusivamente pixel DQ3 o DQ4 e conserva i
campioni validi. Il riferimento, il confronto PSF finale, le scale,
gli spostamenti stellari e il supporto di misura restano fissi.
Si riproducono le 51 misure integrate e spaziali originarie.

| Raggio | Gaussiano originario entro ±5% integrato | Gaussiano riportato entro ±5% integrato | Empirico entro ±5% integrato | Empirico con scarto spaziale assoluto ≤5% |
| --- | ---: | ---: | ---: | ---: |
| 1,5″ | 0/17 | 0/17 | 7/17 | 5/17 |
| 2,5″ | 14/17 | 15/17 | 17/17 | 4/17 |
| 3,5″ | 15/17 | 15/17 | 17/17 | 3/17 |

A 2,5″ il kernel empirico riduce lo scarto assoluto per pixel in
13/17 casi rispetto al gaussiano riportato. La mediana dello
scarto assoluto per pixel scende da 11,97% a 11,90%.
I due template della posa c4d_190109_072858 peggiorano rispetto
al gaussiano riportato anche sulla nebulosa. Quella posa era già
un controesempio nei controlli stellari. Il risultato conserva
le due configurazioni per le analisi successive.

Il riferimento unico da 590,7106 s appartiene a un'altra
esposizione. La soglia di accordo integrato riguarda quel
confronto e non qualifica struttura, fedeltà alla posa da 800 s
prima della saturazione o intervalli d'incertezza.

Le due esecuzioni hanno prodotto lo stesso SHA-256 per il JSON:
4b4513ef8baab109c7d96c182b3ef93caa09e43cfc15c8e0094dec019f859565.
