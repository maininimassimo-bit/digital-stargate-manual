# BKL-046 · IC 1805, prevedibilità dei residui vettoriali rispetto a Gaia

La rilettura dei RAW ha riprodotto il rapporto Gaia originale e conservato le componenti dei 1.123 residui. Dei 630 casi che superano il taglio G1/G2, 319 su 27 stelle e 28 pose soddisfano i requisiti comuni per due correzioni diagnostiche. La prima sottrae la mediana delle almeno otto pose precedenti della stessa stella. La seconda usa almeno dodici stelle in altre celle della stessa posa. Entrambe sono valutate sulle stesse associazioni.

| Predizione | P90 del residuo differenziale (px) | Associazioni entro 0,30 px |
| --- | ---: | ---: |
| Senza correzione aggiuntiva | 0,248 | 304/319 |
| Mediana delle pose precedenti della stessa stella | 0,214 | 315/319 |
| Mediana delle altre celle della stessa posa | 0,253 | 299/319 |

Il vantaggio P90 della prima correzione rimane fra 0,030 e 0,038 px omettendo una stella alla volta dai risultati e fra 0,030 e 0,037 px omettendo una posa. Queste omissioni descrivono la sensibilità del punteggio. Il test mostra una componente prevedibile sulla stessa stella in questa sequenza. Non identifica la causa fisica e non prova un miglioramento su stelle nuove o sui kernel.

Due esecuzioni hanno prodotto gli stessi vettori e lo stesso rapporto. I vettori restano su H e O e la loro impronta è nel rapporto pubblico. Per riprodurre usare verifica.py con la radice dei dossier Gaia e RAW, la directory delle DLL, quella delle dipendenze Python e due nuovi output per rapporto e vettori. Zero prove native e zero chiusure scientifiche. [Controllo G1/G2 con Gaia](../cfa-ic1805-parita-gaia-20261203/README.md)
