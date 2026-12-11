# BKL-046 — Sottrazione del continuo nelle nuove aperture di 30 Doradus

Si ripetono esattamente il confronto di copertura e i contrasti pubblicati di DeMCELS per le due nuove aperture. N662, r, le due esposizioni N673 e il prodotto con continuo sottratto utilizzano gli stessi campioni. Agli ingressi di ciascuna tessera si applica lo stesso kernel diagnostico e la stessa maschera. In tutti i casi l'intersezione conserva esattamente il supporto precedente. La formula riprende le larghezze nominali e l'equazione 6 del rilascio. [Metodo DeMCELS](https://arxiv.org/html/2409.04846v1#S4.SS3)

| Stimatore dell'anello | N662, segni riprodotti | N662 meno r | Eq. 6 con N673 60 s | Eq. 6 con N673 400 s |
| --- | ---: | ---: | ---: | ---: |
| Mediana | 4/8 | 8/8 | 8/8 | 8/8 |
| Media | 4/8 | 8/8 | 8/8 | 8/8 |

Con la mediana dell'anello, l'errore assoluto mediano rispetto al prodotto pubblicato scende da 28,38 DN con la sottrazione semplice a 8,06 DN con la formula e N673 da 60 s, o 7,69 DN con N673 da 400 s. La formula migliora rispettivamente 6 e 7 degli 8 casi rispetto a N662 meno r. Con la media dell'anello migliora tutti gli 8 casi in entrambe le versioni. Il rapporto conserva i termini lineari e tutte le eccezioni.

Il contributo della sottrazione è compatibile con il recupero del segno del prodotto finale su queste aperture. I casi condividono pixel e tessere. La ricostruzione usa prodotti già combinati e larghezze di kernel approssimate. Restano aperte la PSF del prodotto sottratto, la calibrazione fisica e la verifica nativa. Due repliche hanno prodotto risultati identici.