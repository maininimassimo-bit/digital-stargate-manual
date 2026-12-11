# BKL-046 — Sostituzione congiunta di bias e flat su celle di cielo comuni

Il banco usa tre notti verificabili per campo. Trasferisce i centri dei riquadri da 64 px tramite WCS e mantiene il supporto comune alle tre pose. Ogni riquadro ha almeno l'80% di pixel DQ zero, finiti, con bias finiti e flat positivi per tutti i confronti. In ciascun campo, alle pose di una coppia vengono applicate a turno le stesse quattro coppie di bias e flat realmente archiviate, compresa la coppia della posa di cui manca l'header completo.

La sostituzione lineare isolata usa la formula S' = (S F_orig + B_orig − B_alt) / F_alt. S rappresenta il valore scientifico usato come proxy per l'uscita dello stadio ad alta frequenza. Bias e flat sono i valori originali delle mappe, senza rinormalizzare il flat. Il calcolo separa contributo additivo, moltiplicativo e termine di interazione prima di ricomporli a livello di pixel. Il confronto della mediana tra notti usa le medesime celle per il dato osservato e per ogni sostituzione.

| Campo e notti | Celle comuni | Differenza mediana osservata (DN) | Cambiamento massimo con una calibrazione comune (DN) |
| --- | ---: | ---: | ---: |
| M20, 22 giugno → 8 luglio 2018 | 60 | −238,23 | 0,05 |
| M20, 22 giugno → 9 luglio 2018 | 60 | −234,34 | 0,68 |
| M20, 8 → 9 luglio 2018 | 60 | +3,82 | 0,79 |
| Orione, 4 settembre → 25 novembre 2018 | 1188 | +864,39 | 0,91 |
| Orione, 4 settembre 2018 → 7 gennaio 2019 | 1188 | −447,04 | 0,24 |
| Orione, 25 novembre 2018 → 7 gennaio 2019 | 1188 | −1310,81 | 1,35 |

Il cambio congiunto delle mappe provate ha un effetto ridotto sul grande divario M20 del 22 giugno. La variazione è proporzionalmente più importante nel confronto tra le due notti di luglio. Il banco non rifà il preprocessamento e lascia fuori starflat, linearità, dose ottica indipendente e rumore. Due pose scientifiche restano escluse per mancanza di header completi. Nessuna chiusura scientifica e nessun avvio PixInsight. [Calibrazione strumentale ZTF, § 6.5](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_pipelines_deliverables.pdf#page=24)

Il rapporto usa le acquisizioni congelate per otto bias e otto flat e il verificatore geometrico con impronta esatta. La seconda esecuzione ha riprodotto il riscontro byte per byte.
