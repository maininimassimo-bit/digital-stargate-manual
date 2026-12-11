# BKL-046 | Verifica prospettica su quattro visite NGC 663

Sono disponibili tutti i dodici FITS delle quattro esposizioni congelate. Le quattro PSF centrali coincidono con i rispettivi log di elaborazione. Si mantengono le correzioni già stimate nel Cigno e in Orione, applicandole separatamente. La calibrazione nominale locale usa stelle PS1 isolate e divise in campioni di stima e verifica, disgiunti dalle coppie. Il fit mantiene lo stesso supporto di pixel, le maschere e il fondo affine per tutte le larghezze.

Risultano complete **67 coppie e 1.689 stelle di controllo** in tutte le visite. Le coppie complete per fascia sono 6, 30 e 31. La statistica riporta la mediana delle variazioni appaiate dello scarto assoluto della magnitudine totale rispetto alla PSF nominale, aggregando prima le divisioni spaziali e poi le quattro visite per coppia.

| Larghezza | Campo donatore | Coppie da 2–3″ migliorate | Delta mediano 2–3″ | Coppie totali migliorate | Delta mediano 2–6″ |
| --- | --- | ---: | ---: | ---: | ---: |
| 0,90 | Cigno | 5/6 | −0,00804 mag | 31/67 | +0,00130 mag |
| 0,90 | Orione | 4/6 | −0,01814 mag | 28/67 | +0,00472 mag |
| 1,10 | Cigno | 0/6 | +0,03432 mag | 28/67 | +0,00301 mag |
| 1,10 | Orione | 0/6 | +0,04437 mag | 25/67 | +0,00359 mag |

Il risultato sul nuovo campo sostiene l'effetto nello strato 2–3″ a larghezza 0,90 con entrambi i donatori. Nell'intero intervallo 2–6″ la mediana peggiora leggermente con entrambi. Il confronto usa PS1 come riferimento e le stesse coppie ricorrono nelle visite. L'accuratezza assoluta, la portata del risultato su altri campi e la prova nativa in PixInsight restano aperte.

Due esecuzioni hanno prodotto lo stesso JSON. Il pacchetto incrementale comprende gli ultimi due FITS e i log, il fit, i report e le impronte delle sorgenti. I prodotti precedenti sono negli archivi già verificati su H: e K:. Per riprodurre usare `OPENBLAS_NUM_THREADS=1` e Python `-I -S -B misura-quattro-visite.py`, passando il runtime scientifico, il sorgente `fit-congiunto-stack.py`, il riscontro congelato delle correzioni e un output assente. [Coorte preregistrata](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/96df8121affe0994e796f4183b865bb3a10e7344) · [Controlli isolati](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/f34f4f0dce40a2fba3eafa0c533bdf8b3411ba92)
