# BKL-046 · Originali su proiezioni WCS e metadati v719

Il lotto ripristina i byte di 35 rapporti della conoscenza storica v1.146. Le impronte sono verificate contro la capsula e l'inventario v590. Sono preservati anche i risultati contrari alle previsioni, i valori non finiti e le prove limitate alla riproduzione di acquisizioni esistenti. [Impronte](impronte.json)

| Ordinali | Evidenza preservata | Limite |
| --- | --- | --- |
| 194, 196–198, 201–202, 205, 207–208 | Riconciliazione della matrice, verifiche del registro e degli ingressi, replay e previsioni non osservate | Gli audit stabiliscono identità, continuità e portata delle evidenze. La verifica del registro non chiude i requisiti scientifici. |
| 211–212, 215–216, 219–220 | Lettura di AstrometricMetadata, helper nativi, griglia e persistenza delle proprietà | I casi descritti non esauriscono le dipendenze, i formati e l'accuratezza sul cielo. |
| 221–234 | DMath, proiezioni, bordi, casi nulli e non finiti | I valori nulli sono separati dai round trip finiti. Le tolleranze riguardano il dominio numerico provato. |
| 235–239, 242 | Parser WCS, fallback, propagazione di valori non finiti e riscontro degli archivi | Le catture e il replay non equivalgono a una nuova soluzione astrometrica indipendente. |

Un controllo separato sui quattro rapporti rinviati nei lotti precedenti ha confermato riferimenti a percorsi da esaminare. Tali rapporti restano nella custodia originale e fuori da questo lotto.

Per riprodurre le copie eseguire estrai.py con la capsula, l'inventario e una directory vuota. Nessuna prova nativa nuova e nessuna chiusura scientifica. [Lotto v718](../bkl046-conoscenza-bpp-imagesolver-v718/README.md)