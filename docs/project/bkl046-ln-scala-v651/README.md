# BKL-046 — Risposta alla scala LocalNormalization

La rilettura dell'archivio PixInsight build 1706 ha verificato lo SHA-256 di 37 artefatti e ha confrontato bit per bit sette XISF con i campioni registrati. I conteggi e gli errori fotometrici sono stati ricalcolati sui 64 punti già definiti nell'archivio, con la stessa apertura quadrata e lo stesso anello di fondo.

| Metodo | RMSE dei pixel a scala 32 | RMSE dei pixel a scala 128 | RMSE delle aperture a 32 | RMSE delle aperture a 128 |
| --- | ---: | ---: | ---: | ---: |
| PSFSignal | 0,0011915 | 0,0028646 | 0,0024516 | 0,0049102 |
| Multiscale | 0,0015185 | 0,0030936 | 0,0583973 | 0,0579325 |

Passando da 32 a 128, il confronto pixel peggiora in entrambi i metodi. Per Multiscale l'errore relativo calcolato sulle aperture scende di circa 0,8%. I due metodi hanno impostazioni diverse per localScaleCorrections. La prova controlla la scala all'interno di ciascun metodo.

A scala 1.024 entrambi i tentativi sulla geometria 256 × 256 sono stati respinti con una diagnostica di dimensioni insufficienti. I due XISF di uscita coincidono bit per bit con l'input. Il campo è sintetico e privo di rumore. Restano da qualificare la risposta su campi indipendenti e il dominio operativo.

Il verificatore usa Python e la libreria standard. Richiede la directory degli archivi storici, il [verificatore affine v648](../bkl046-ln-consumatore-v648/verifica.py) e il percorso di un nuovo JSON.

[Riscontro](riscontro.json) · [Verificatore](verifica.py)
