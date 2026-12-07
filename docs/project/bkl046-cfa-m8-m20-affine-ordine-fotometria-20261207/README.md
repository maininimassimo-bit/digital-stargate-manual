# M8–M20 · Effetto della mappa affine sulla fotometria CFA

Il confronto rilegge l'archivio calibrato, riproduce il riscontro precedente e applica i due fit affini congelati agli stessi campioni. La variante binned usa alternativamente il centro del fit mosaic o il proprio centro. In entrambe le calibrazioni, 38 stelle hanno supporto comune in rosso e blu e 53 in verde.

| Geometria | P90 del disaccordo fra metà in blu, CFA diretto A/B | Debayer anticipato A/B |
| --- | ---: | ---: |
| Fit mosaic | 2,386% / 2,334% | 2,086% / 2,064% |
| Fit binned, centro mosaic | 2,121% / 2,119% | 2,174% / 2,132% |
| Fit binned, proprio centro | 2,334% / 2,286% | 2,098% / 2,082% |

Il debayer anticipato riduce il disaccordo in blu con il fit mosaic e con il fit binned ricentrato. Il CFA diretto ha il P90 minore con il fit binned e il centro mosaic. In rosso e verde il CFA diretto ha il P90 minore in tutte e sei le configurazioni. Il massimo P90 della variazione di flusso medio rispetto al fit mosaic passa da 0,522% con il fit binned e il centro fisso a 0,187% con il ricentraggio. L'effetto osservato riguarda la scelta della mappa insieme al centro dell'apertura e al supporto congelato.

Per riprodurre, passare a trasferisci.py la cartella del confronto precedente e lo ZIP dei mosaici calibrati M8–M20 v2. Due esecuzioni hanno prodotto lo stesso JSON. Restano aperte la calibrazione assoluta e la verifica nativa PixInsight.
