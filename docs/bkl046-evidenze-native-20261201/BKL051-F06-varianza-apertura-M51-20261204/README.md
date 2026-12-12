# BKL-051 F06 · Varianza per aperture sui bias e flat M51

Sono state rilette le stesse 60 immagini XISF UInt16 originali, in 30 coppie disgiunte del disegno CAL. Per ogni coppia si confronta la varianza delle somme in blocchi con la varianza attesa sommando pixel indipendenti. Si usano blocchi disgiunti per ogni origine e fino a quattro origini per scala. Due permutazioni riproducibili conservano la distribuzione dei residui per pixel, eliminando la struttura spaziale.

| Serie | Rapporto mediano 1×32 orizzontale | Rapporto mediano 32×1 verticale | Rapporto mediano 64×64 |
|---|---:|---:|---:|
| Bias ottobre | 0,661 | 1,005 | 2,394 |
| Flat Blu | 0,998 | 1,001 | 1,026 |
| Flat Green | 0,998 | 0,999 | 1,054 |
| Flat Hα | 0,998 | 0,999 | 1,006 |
| Flat L-Pro | 0,998 | 1,000 | 1,017 |
| Flat Red | 0,997 | 0,999 | 1,053 |

Il rapporto atteso sotto indipendenza è circa uno, come nei controlli permutati. Nei bias la riduzione per blocchi orizzontali e l'aumento a scala larga compaiono contemporaneamente. La coppia CAL-074/CAL-075 si distingue a 64×64, con rapporto da 81,0 a 112,3 secondo l'origine del blocco. Nelle altre quattro coppie la stessa misura va da 1,15 a 2,70. La mediana dei flat alle scale studiate rimane vicina all'indipendenza. Origini diverse riusano pixel e i controlli permutati sono un riferimento descrittivo.

Questi valori mostrano dove la varianza per pixel può sottostimare la varianza di un'apertura nei bias storici. Restano da chiarire la causa della coppia anomala e il comportamento nei bias e nei flat di una stessa sessione controllata. La qualifica scientifica della calibrazione e la prova nativa della candidata restano aperte.

Due implementazioni numeriche, raggruppamento diretto e somme integrali, concordano su 6.120 valori con differenza relativa massima di 1,31 × 10⁻¹³. I rapporti completi restano su K: e la sintesi ne registra le impronte.
